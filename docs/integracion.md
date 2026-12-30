# Integración con los equipos

## Procedencia

La versión inicial de voice, profiles, tests y collect.py se escribió a partir de los contratos documentados.
El código fuente final de los equipos no estaba íntegro en el archivo de conversaciones.
tools/label_local.py procede de C04, mensaje 193. Fue una propuesta para etiquetar un inventario local.
Trabaja sobre una copia de inventory.csv y holdout_medium_turbo_v2 junto al script. Guarda cambios en el CSV.
El índice origen.csv cuenta entradas recuperadas por hilo. Algunos mensajes sin texto no están en la extracción.
Los hashes extraídos pueden identificar dependencias u otros objetos. Confirma cada revisión con Git.

## Fuentes originales

En cada equipo que contenga proyectos bajo ~/m5 ejecuta desde esta copia:

```bash
python3 tools/collect.py "$HOME/m5"
```

El recolector lee HEAD de cada repositorio Git independiente. Exporta código seleccionado y un manifiesto SHA-256
a private/sources/componente/commit. Omite cambios sin confirmar, ficheros sin seguimiento, submódulos, enlaces,
binarios y configuraciones fuera de su lista. Revisa manualmente código y secretos antes de compartir.
Los archivos exportados no sustituyen una copia completa. Si una carpeta no usa Git, conserva aparte su árbol original.
El recolector no instala software, no sube datos y no sobrescribe exportaciones existentes.

| Directorio original | Integración pendiente |
|---|---|
| voice_terminal | CoreS3, ESP-IDF 5.4.4, doble micrófono, VAD de 800 ms, pre-roll de 1 s. Contrastar una captura real con replay. |
| ws_server | Comparar app.py, asr_pipeline.py, intent_router.py y usb_transport.py. Ejecutar su suite propia antes de sustituir adaptadores. |
| atoms3_network | Revisar firmware de gateway USB y nodo ESP-NOW, acuses y estado real del LED. Evitar reintentos ante estado incierto. |
| tts-lab | Conservar el entorno separado de Piper. Validar el contrato IPC y medir memoria junto a Whisper y Qwen. |

En la Xavier se documentaron 8 GB compartidos, CUDA 11.4, sm_72, Whisper en GPU y Qwen en CPU.
Mantener el servidor original de Python 3.8 separado del entorno de referencia 3.11.
Comprobar respuesta de texto, síntesis, reproducción y actuación por separado antes de medir la cadena física.

## Contrato del banco local

Se basa en C03 m96. Una captura por conexión. Enviar primero un mensaje de texto JSON:

```json
{"type":"audio_start","id":1,"mode":"stream","encoding":"pcm_s16le","sample_rate":16000,"bits":16,"channels":1}
```

Enviar PCM binario mono sin cabecera, hasta 512000 bytes. Cerrar con texto JSON.
Ejemplo para 32000 bytes de silencio:

```json
{"type":"audio_end","id":1,"bytes":32000,"samples":16000,"overflow":0,"crc32":"5bd12871"}
```

CRC32 se calcula sobre el PCM concatenado. Si se envía duration_ms debe coincidir exactamente con bytes/32.
El receptor de referencia acepta una captura por conexión. El firmware histórico contempla conexión persistente y contadores adicionales.
No se ha certificado compatibilidad con ese firmware. Para sustituir el simulador, exigir confirmación del gateway antes de comunicar éxito físico.
