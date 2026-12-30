# Evaluación

Los datos y scripts proceden del análisis de Smartcomp(1).xlsx y de los registros del proyecto.
Se excluyeron chats completos, imágenes y audios. Las figuras ya están en figures.
Desde la raíz, en un entorno con NumPy y Matplotlib:

```bash
python3 benchmarks/scripts/plot_results.py
```

Para volver a extraer mediciones desde el libro privado original, opcional:

```bash
python3 benchmarks/data/recompute.py 'private/Smartcomp(1).xlsx' --out-dir private/recomputed
```

El script valida 48 inferencias residentes, 30 mediciones tras pausas, 86 capturas y 64 envíos.
Los dos primeros conjuntos se exportan como CSV. Los demás CSV conservan observaciones o resúmenes por etapa.
Las 48 ejecuciones incluyen repeticiones. asr_comparison resume el ensayo de 57 grabaciones.
La traza física de conocimiento general en latency.csv corresponde a una única petición desde audio_end hasta texto.
No sumes métricas de sesiones distintas. Las cifras históricas no describen el rendimiento de la implementación de referencia.

Para nuevos ensayos registra revisión, modelo, configuración de relojes, calentamiento, hablante anonimizado, duración,
ruta, resultado y tiempos monotónicos por etapa. Conserva fallos. Compara las mismas entradas e informa mediana y p95 con el tamaño de muestra.
