# Qualidade do perfil

[English](quality.md) · [Português](quality.pt-BR.md) · [Español](quality.es.md)

Execute `python -m unittest discover -s tests -v` e `python scripts/validate_profile.py` com Python 3.12. O job Profile quality roda no Ubuntu em PRs, pushes na main e execuções manuais. Verifica READMEs obrigatórios e pares de badges de idioma, referências locais, texto alternativo das imagens, XML SVG e padrões selecionados de segredos. As verificações locais são offline; disponibilidade de URLs HTTPS externas, âncoras, renderização completa do Markdown, qualidade da tradução e detecção abrangente de segredos exigem revisão separada. Esta é a etapa inicial: checks obrigatórios, squash exclusivo e proteção de branches devem ser configurados separadamente após comprovação do CI. Não ignore revisões nem faça push direto na main.
