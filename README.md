# Exbi Edge Voice

Base de desarrollo local para asistentes en español. Versión 0.1.0 de referencia.
Funciona en PC sin placa ni modelos para probar órdenes, conocimiento configurable y transporte.
La arquitectura objetivo combina CoreS3, Jetson Xavier NX y nodos AtomS3 Lite.

## Primer uso

Desde la raíz del repositorio con Python 3.11. El enrutamiento y las pruebas usan la biblioteca estándar.

```bash
python3 -m unittest discover -s tests -v
python3 -m voice "Hola ESP, enciende la luz de la cocina" "Apaga la luz de la cocina"
python3 -m voice --profile laboratorio "¿Qué terminal usamos?"
python3 -m voice "Enciende la luz de la sala"
```

El estado de cada luz se simula en memoria durante el proceso. La tercera orden devuelve CLARIFICATION.
Para añadir una instalación copia un JSON de profiles y cambia los dispositivos y preguntas.
El nombre del archivo sin extensión se convierte en el valor de --profile. Usa nombres en minúsculas sin artículo inicial.
Las preguntas exactas se resuelven localmente. Solo las preguntas generales admitidas pasan al modelo.
Las respuestas nunca se interpretan como comandos. El diccionario de preguntas es estático.

## Transporte y audio

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install websockets==16.0
python -m voice.stream
```

En otra terminal desde la raíz ejecuta `.venv/bin/python -m voice.replay` para enviar un segundo de silencio, o añade una ruta WAV.
El receptor escucha solo en 127.0.0.1:8765, guarda el WAV en private y responde con el nombre.
Elimina las grabaciones cuando dejen de ser necesarias. El receptor de laboratorio carece de autenticación y cuota de disco.
No lo expongas a Internet.

## Modelos opcionales

Copia models.example.json a private/models.json y ajusta las rutas a tus ejecutables y modelos locales.
Para Piper coloca también la configuración de la voz junto al ONNX. Ejemplos independientes:

```bash
python3 -m voice --models private/models.json "¿Qué es la robótica?"
python3 -m voice --models private/models.json --wav private/entrada.wav --speak private/salida.wav
```

Los adaptadores CLI lanzan procesos por solicitud. Verifica las opciones de tu compilación antes de usarlos.
La salida WAV es un archivo nuevo. No hay reproducción automática. Para mediciones de residencia se requiere el worker original.

## Continuar el desarrollo

- [Arquitectura, contrato de audio y recuperación de los repositorios](docs/integracion.md)
- [Datos y reproducción de experimentos](benchmarks/README.md)
- [Índice de chats y referencias por verificar](docs/origen.csv)
- [Historial de hitos de los chats](benchmarks/data/milestones.csv)

Se recomienda mantener esta copia privada. Quedan pendientes la licencia de distribución y la validación de los componentes originales.
