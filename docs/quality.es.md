# Calidad del perfil

[English](quality.md) · [Português](quality.pt-BR.md) · [Español](quality.es.md)

Ejecuta `python -m unittest discover -s tests -v` y `python scripts/validate_profile.py` con Python 3.12. El job Profile quality se ejecuta en Ubuntu para PR, pushes a main y ejecuciones manuales. Comprueba README obligatorios y pares de insignias de idioma, referencias locales, texto alternativo de imágenes, XML SVG y patrones seleccionados de secretos. Las comprobaciones locales son sin conexión; disponibilidad de URL HTTPS externas, anclas, renderizado completo de Markdown, calidad de traducción y detección integral de secretos requieren revisión separada. Es la etapa inicial: los checks obligatorios, squash exclusivo y protección de ramas se configuran por separado tras comprobar CI. No omitas revisiones ni hagas push directo a main.
