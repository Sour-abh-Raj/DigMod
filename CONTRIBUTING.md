# Contributing to DigMod

Thank you for your interest in contributing to DigMod.

## Scope of contributions

This repository is the reproducibility companion to an academic paper currently under review. Contributions that improve reproducibility, fix bugs in the implementation, or extend the framework to new IAMs or countries are welcome.

## What we accept

- Bug fixes in `dice_base.py` or other code files
- New country calibrations for the dispatch bias model
- Extensions to additional IAMs (e.g., REMIND, IMAGE)
- Documentation improvements
- Tests that increase confidence in results
- Visualisation improvements

## What we do not accept (yet)

- Changes to the core scientific claims — these are frozen pending peer review
- New modules that alter the DigMod channel formulas without a validated derivation

## How to contribute

1. Open an Issue describing the change before starting work
2. Fork the repository
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make changes; run existing tests: `pytest code/`
5. Submit a Pull Request referencing the Issue

## Code standards

- Python: formatted with `black`, sorted with `isort`, linted with `flake8`
- All functions must have at minimum a one-line docstring
- Numerical results must be reproducible with a fixed random seed (`numpy.random.default_rng(42)`)
- No credentials, API keys, or GAMS license codes in any committed file

## Reporting issues

Use the GitHub Issues tracker. For security issues, see [SECURITY.md](SECURITY.md).

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
