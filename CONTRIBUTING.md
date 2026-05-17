# Contributing to Curler

Thanks for your interest in contributing! Bug reports, feature requests, and pull requests are all welcome.

## Reporting Issues

Before opening an issue, search existing issues to avoid duplicates. When reporting a bug, include:
- Your OS and browser
- Python and Node.js versions (`python3 --version`, `node --version`)
- Steps to reproduce
- What you expected vs. what actually happened

## Development Setup

```bash
git clone https://github.com/YOUR_USERNAME/curler.git
cd curler

# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..

# Frontend
cd frontend
npm install
cd ..

# Start both servers
./start.sh
```

## Making Changes

1. Fork the repository and create a feature branch from `main`.
2. Keep changes focused — one feature or fix per pull request.
3. Test your changes manually before opening a PR.
4. Update the README if you're adding or changing user-facing behaviour.

## Pull Request Guidelines

- Use a clear, descriptive title.
- Describe what the change does and why.
- Link any related issues with `Closes #123`.

## Code Style

- **Python**: follow PEP 8; use type hints where practical.
- **TypeScript/React**: match the existing style (no framework CSS, plain `.css` files per component).
- No new runtime dependencies without discussion.

## Security

If you discover a security vulnerability, please **do not** open a public issue. Email the maintainers directly so it can be addressed before disclosure.

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
