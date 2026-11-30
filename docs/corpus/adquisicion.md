# Adquisición del corpus semilla V0.1

## Fuente y alcance

- Santiago-Benito et al. (2025), [artículo](https://www.mdpi.com/2306-5729/10/7/94).
- DOI versionado: [10.6084/m9.figshare.28557182.v1](https://doi.org/10.6084/m9.figshare.28557182.v1).
- [API Figshare v2](https://docs.figshare.com/v2/), artículo 28557182, versión 1.
- 14 587 pares reportados; cantidad real pendiente de auditoría.
- Licencia CC BY 4.0 declarada en la publicación; derechos de los textos de origen pendientes de revisión.
- El corpus amplía Tonja et al. (2023); no sumar ambos sin comprobar solapamientos.

El propósito es adquirir bytes originales y metadatos. No se extraen archivos comprimidos, no se normaliza texto, no se asignan variantes ni particiones, y no se autoriza su uso para entrenamiento.

## Ejecución

Desde la raíz del repositorio, con Python 3.12 y uv:

```bash
uv sync --locked
uv run --locked python src/mixteco_espanol_traductor/acquisition.py
```

El comando requiere acceso a Figshare. No necesita token. Si el destino existe,
se detiene sin reemplazarlo. Las descargas incompletas se eliminan.

Resultado esperado:

```text
data/raw/santiago_benito_2025_v1/
├── archivos originales de Figshare
├── figshare_metadata.json
└── manifest.json
```

El manifiesto registra DOI, versión, licencia reportada, identificadores, tamaños,
MD5 de Figshare y SHA-256 calculado localmente. Los hashes verifican integridad,
no exactitud de la traducción ni autorización legal. No se agregan archivos
originales a Git. DVC se utilizará después de revisar derechos y acordar un
almacenamiento remoto autorizado; esta fase no configura ni publica datos.

## Validación

```bash
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pre-commit run --all-files
```

Las pruebas usan respuestas simuladas; la descarga real es una prueba de
integración independiente pendiente. Revisar los archivos reales y su licencia
antes de continuar con la alineación, deduplicación y auditoría de variantes.
