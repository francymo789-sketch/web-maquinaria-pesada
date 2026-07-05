# Publicar en Render

Este proyecto ya esta preparado para publicarse como pagina web Flask en Render.

## Archivos importantes

- `app_flask.py`: aplicacion web.
- `requirements.txt`: dependencias para Render.
- `Procfile`: comando de inicio para produccion.
- `datos/`: archivos JSON usados como almacenamiento.

## Pasos

1. Sube la carpeta del proyecto a GitHub desde la pagina web.
2. Entra a https://render.com y crea una cuenta.
3. Selecciona `New +` y luego `Web Service`.
4. Conecta tu repositorio de GitHub.
5. En la configuracion usa:
   - Runtime: Python
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app_flask:app`
6. Presiona `Deploy Web Service`.

Render generara un enlace publico parecido a:

```text
https://nombre-del-proyecto.onrender.com
```

## Nota importante

El proyecto usa archivos JSON locales. Sirve para demostracion academica, pero en hosting gratuito los datos pueden reiniciarse si el servicio se reconstruye. Para un sistema real conviene migrar luego a una base de datos.
