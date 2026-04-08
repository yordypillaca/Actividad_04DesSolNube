# Contenedores Microservicios - Sem04

## Índice

- [Entregables incluidos](#entregables-incluidos)
- [Nota importante sobre ONPE/RENIEC](#nota-importante-sobre-onpereniec)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Requisitos locales (sin Docker)](#requisitos-locales-sin-docker)
- [Pasos de instalación y ejecución (modo real ONPE)](#pasos-de-instalación-y-ejecución-modo-real-onpe)
- [Ejecucion local (modo mock / sin navegador)](#ejecucion-local-modo-mock--sin-navegador)
- [Formato de entrada (solo Excel)](#formato-de-entrada-solo-excel)
- [Docker - version base](#docker---version-base)
- [Docker - version optimizada](#docker---version-optimizada)
- [Docker - version multistage](#docker---version-multistage)
- [Verificacion](#verificacion)
- [URL del repositorio](#url-del-repositorio)

## Entregables incluidos

- `Dockerfile`
- `Dockerfile.optimizado`
- `Dockerfile.multistage`
- `README.md`

## Nota importante sobre ONPE/RENIEC

El portal de consulta electoral suele aplicar mecanismos anti-bot (captcha/protecciones de navegador).  
Por ese motivo, la app puede ejecutarse en modo real (`USE_BROWSER_SCRAPER=true`) o modo mock (`USE_BROWSER_SCRAPER=false`).

Cuando exista un endpoint oficial automatizable o un convenio interno, se puede reemplazar la funcion `query_onpe_or_mock()` en `app.py`.

## Estructura del proyecto

- `app.py`: interfaz web y procesamiento de DNI.
- `requirements.txt`: dependencias de Python.
- `.dockerignore`: reduce contexto de build.

## Requisitos locales (sin Docker)

- Python 3.11+
- pip

## Pasos de instalación y ejecución (modo real ONPE)

Este modo usa navegador automatizado (Playwright) para leer los datos reales desde la web.

```powershell
pip install -r requirements.txt
playwright install chromium
$env:USE_BROWSER_SCRAPER="true"
python app.py
```

Abrir en: [http://localhost:5000](http://localhost:5000)

## Ejecucion local (modo mock / sin navegador)

```powershell
pip install -r requirements.txt
$env:USE_BROWSER_SCRAPER="false"
python app.py
```

Abrir en: [http://localhost:5000](http://localhost:5000)

## Formato de entrada (Excel)

Archivo Excel (`.xlsx` o `.xls`) con una columna llamada `dni`:

```csv
dni
12345678
87654321
```

## Docker - version base

```bash
docker build -t consulta-miembro-mesa:1.0.0 .
docker run -d -p 5000:5000 --name consulta-base consulta-miembro-mesa:1.0.0
```

## Docker - version optimizada

```bash
docker build -f Dockerfile.optimizado -t consulta-miembro-mesa:1.1.0-alpine .
docker run -d -p 5000:5000 --name consulta-opt consulta-miembro-mesa:1.1.0-alpine
```

## Docker - version multistage

```bash
docker build -f Dockerfile.multistage -t consulta-miembro-mesa:1.2.0-multistage .
docker run -d -p 5000:5000 --name consulta-ms consulta-miembro-mesa:1.2.0-multistage
```

## Verificacion

```powershell
docker ps
docker logs consulta-base
docker images | findstr consulta-miembro-mesa
```

## URL del repositorio

`https://github.com/yordypillaca/Actividad_04DesSolNube.git`
