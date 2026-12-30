#!/usr/bin/env python3
"""Reanalyse the supplied XLSX without running hardware or executing cell formulas.

Usage: python3 recompute.py 'Smartcomp(1).xlsx' --out-dir recomputed
Python standard library only. The original workbook remains untouched. Extracted
chat text is used solely as data. No external URLs are fetched.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, math, re, statistics, unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

NS = {'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def read_workbook(path):
    sheets = {}
    with ZipFile(path) as z:
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS):
                strings.append(''.join(t.text or '' for t in si.iter('{'+NS['m']+'}t')))
        rels = {r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        for sh in ET.fromstring(z.read('xl/workbook.xml')).findall('m:sheets/m:sheet',NS):
            target = rels[sh.attrib['{'+NS['r']+'}id']]
            target = target.lstrip('/') if target.startswith('/') else 'xl/'+target
            rows = {}
            for row in ET.fromstring(z.read(target)).findall('m:sheetData/m:row',NS):
                cells = {}
                for c in row.findall('m:c',NS):
                    val = c.find('m:v',NS)
                    value = val.text if val is not None else ''
                    typ = c.attrib.get('t')
                    if typ == 's': value = strings[int(value)] if value else ''
                    elif typ == 'inlineStr': value = ''.join(t.text or '' for t in c.iter('{'+NS['m']+'}t'))
                    elif value:
                        try: value = float(value) if '.' in value or 'e' in value.lower() else int(value)
                        except ValueError: pass
                    cells[re.sub(r'\d','',c.attrib['r'])] = value
                rows[int(row.attrib['r'])] = cells
            sheets[sh.attrib['name']] = rows
    return sheets

def chat_message(sheet, number):
    parts = [(r['C'],n,r.get('E','')) for n,r in sheet.items()
             if r.get('A')==number and isinstance(r.get('C'),int)
             and r.get('B') in ('Usuario','ChatGPT')]
    parts.sort()
    return ''.join(p[2] for p in parts), [f'E{p[1]}' for p in parts]

def normalize(text):
    text = unicodedata.normalize('NFC',text.lower())
    return ' '.join(''.join(c if unicodedata.category(c)[0] in ('L','N') or c.isspace() else ' ' for c in text).split())

def distance(a,b):
    prev = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row = [i]
        for j,y in enumerate(b,1): row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev = row
    return prev[-1]

def describe(values):
    return dict(n=len(values),min=min(values),median=statistics.median(values),
                mean=statistics.mean(values),p95_nearest_rank=sorted(values)[math.ceil(.95*len(values))-1],
                max=max(values),population_sd=statistics.pstdev(values),
                sample_sd=statistics.stdev(values) if len(values)>1 else None)

def export_csv(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook',type=Path)
    parser.add_argument('--out-dir',type=Path,default=Path('recomputed'))
    args=parser.parse_args();args.out_dir.mkdir(parents=True,exist_ok=True)
    wb=read_workbook(args.workbook)
    result={'workbook':args.workbook.name,'sha256':hashlib.sha256(args.workbook.read_bytes()).hexdigest(),
            'normalization':'NFC, lowercase, Unicode punctuation/nonletter/nonnumber -> space; collapse whitespace; preserve accents and numerical representation',
            'scope':'Historical measurements; no new hardware execution; no external waveform access'}
    records=[]
    for n,r in wb['AUTO y MMQ'].items():
        if r.get('A') not in ('AUTO','MMQ') or not isinstance(r.get('E'),(int,float)):continue
        ref=normalize(r['K']);hyp=normalize(r['J']);rw=ref.split();hw=hyp.split()
        records.append(dict(mode=r['A'],round=r['B'],index=r['C'],audio_ms=r['D'],wall_ms=r['E'],encode_ms=r['F'],
            reference=r['K'],hypothesis=r['J'],word_edits=distance(rw,hw),reference_words=len(rw),
            char_edits=distance(ref,hyp),reference_chars=len(ref),wer=distance(rw,hw)/len(rw),
            cer=distance(ref,hyp)/len(ref),rtf=r['E']/r['D'],source=f'AUTO y MMQ!A{n}:K{n}; C07 m125'))
    raw,cells=chat_message(wb['07 Audio a texto'],125)
    found=re.findall(r'RESULT round=(\d+) index=(\d+) audio_ms=([\d.]+) wall_ms=([\d.]+) encode_ms=([\d.]+) rtf=([\d.]+) text=(.*)',raw)
    if len(records)!=48 or len(found)!=48:raise ValueError('Expected exactly 48 records in worksheet and original message')
    for a,b in zip(records,found):
        assert (a['round'],a['index'],a['audio_ms'],a['wall_ms'],a['encode_ms'],a['hypothesis']) == (int(b[0]),int(b[1]),float(b[2]),float(b[3]),float(b[4]),b[6]), 'Worksheet/source mismatch'
    result['resident_source_verification']={'matched_rows':48,'message':'C07 m125','cells':cells,'unique_wavs':8,'rounds_per_mode':3}
    result['resident']={}
    for mode in ('AUTO','MMQ'):
        group=[r for r in records if r['mode']==mode]
        total_audio=sum(r['audio_ms'] for r in group);total_wall=sum(r['wall_ms'] for r in group)
        result['resident'][mode]={'wall_ms':describe([r['wall_ms'] for r in group]),'encode_ms':describe([r['encode_ms'] for r in group]),
            'total_audio_ms':total_audio,'total_wall_ms':total_wall,'global_rtf':total_wall/total_audio,'realtime_multiple':total_audio/total_wall,
            'macro_wer':statistics.mean(r['wer'] for r in group),'micro_wer':sum(r['word_edits'] for r in group)/sum(r['reference_words'] for r in group),
            'macro_cer':statistics.mean(r['cer'] for r in group),'micro_cer':sum(r['char_edits'] for r in group)/sum(r['reference_chars'] for r in group)}
    export_csv(args.out_dir/'resident_48.csv',records)
    pauses=[]
    for n,r in wb['Pausas GPU'].items():
        if r.get('B') not in ('Dinámica','Fija') or not isinstance(r.get('E'),(int,float)):continue
        pauses.append(dict(mode='dynamic' if r['B']=='Dinámica' else 'fixed',round=r['C'],pause_s=r['D'],inference_ms=r['E'],gpu_before_mhz=r['F'],gpu_during_mhz=r['G'],gpu_after_mhz=r['H'],source=f'Pausas GPU!A{n}:J{n}; C04 m{r["A"]}'))
    assert len(pauses)==30
    result['idle']={}
    for mode in ('dynamic','fixed'):
        group=[r for r in pauses if r['mode']==mode]
        result['idle'][mode]={'all':describe([r['inference_ms'] for r in group]),'per_pause':{str(p):describe([r['inference_ms'] for r in group if r['pause_s']==p]) for p in (0,2,5,10,20)}}
    result['idle']['reductions_percent']={str(p):100*(1-result['idle']['fixed']['per_pause'][str(p)]['median']/result['idle']['dynamic']['per_pause'][str(p)]['median']) for p in (0,2,5,10,20)}
    export_csv(args.out_dir/'idle_30.csv',pauses)
    cli=[]
    for lo,hi in ((6,13),(14,21),(22,29),(30,37),(38,45),(46,53)):
        group=[wb['Whisper CLI'][r] for r in range(lo,hi+1)];ws=[];cs=[]
        for r in group:
            ref=normalize(r['E']);hyp=normalize(r['F']);ws.append(distance(ref.split(),hyp.split())/len(ref.split()));cs.append(distance(ref,hyp)/len(ref))
            assert abs(ws[-1]-r['G'])<.0006 and abs(cs[-1]-r['H'])<.0006, 'Historical rounded WER/CER mismatch'
        cli.append(dict(model=group[0]['B'],trim_ms=group[0]['C'],n=8,macro_wer=statistics.mean(ws),macro_cer=statistics.mean(cs),
                        total_minus_load_ms=describe([r['J'] for r in group]),source=f'Whisper CLI!A{lo}:M{hi}; C07 m{group[0]["A"]}'))
    result['cli']=cli
    # Holdout57 stores historical aggregates. Do not imply access to its absent per-WAV CSV.
    fields={7:'intent_correct',9:'strict_action_correct',10:'object_correct',11:'strict_phrase_correct',12:'median_ms',13:'p95_ms',14:'min_ms',15:'max_ms',16:'median_rtf',17:'peak_rss_mib',18:'minimum_memavailable_mib'}
    result['holdout57']={'n':57,'source':'57 audios!C6:D18; C04 m198','status':'Historical aggregates; per-WAV CSV not present',
        'medium':{k:wb['57 audios'][r]['C'] for r,k in fields.items()},'turbo':{k:wb['57 audios'][r]['D'] for r,k in fields.items()}}
    result['holdout57']['medium']['intent_rate']=result['holdout57']['medium']['intent_correct']/57
    result['holdout57']['turbo']['intent_rate']=result['holdout57']['turbo']['intent_correct']/57
    # Endpoint tables are a separate developmental/fault-injection sample.
    sent=[dict(r,source_row=n) for n,r in wb['Envíos'].items() if n>=6 and isinstance(r.get('C'),int) and r.get('D')]
    counts=collections.Counter(r['D'] for r in sent)
    captures=[dict(r,source_row=n) for n,r in wb['Capturas'].items() if n>=6 and isinstance(r.get('F'),(int,float))]
    checked=sum(r['F']==2*r['G'] and abs(r['H']-r['G']/16)<1e-6 for r in captures)
    result['endpoint']={'transmission_attempts':len(sent),'outcomes':dict(counts),'complete_fraction':counts['Envío íntegro']/len(sent),
        'capture_count':len(captures),'capture_byte_sample_duration_consistent':checked,
        'warning':'Capture and send sets are distinct. Trials include induced faults and evolving firmware; not production reliability.'}
    (args.out_dir/'recomputed_metrics.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'Validated {len(records)} resident inferences, {len(pauses)} idle timings, {len(captures)} capture records and {len(sent)} send attempts.')
    print(f'Outputs: {args.out_dir.resolve()}')

if __name__=='__main__': main()
