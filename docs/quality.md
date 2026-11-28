# Profile quality

[English](quality.md) · [Português](quality.pt-BR.md) · [Español](quality.es.md)

Run `python -m unittest discover -s tests -v` and `python scripts/validate_profile.py` with Python 3.12. The Profile quality job runs on Ubuntu for PRs, main pushes and manual runs. It checks required READMEs and paired language badges, local references, image alt text, SVG XML and selected secret patterns. Local checks are offline; external HTTPS reachability, anchor fragments, full Markdown rendering, translation quality and comprehensive secret detection require separate review. This is a bootstrap: mandatory checks, squash-only and branch protections must be configured separately after CI is proven. Do not bypass review or push directly to main.
