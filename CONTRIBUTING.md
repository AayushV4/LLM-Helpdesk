# Contributing to LLM Helpdesk

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## 🤝 How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](../../issues)
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - System information (OS, Python version, etc.)
   - Error messages and logs

### Suggesting Features

1. Check if the feature has been suggested in [Discussions](../../discussions)
2. Create a new discussion with:
   - Clear description of the feature
   - Use case and benefits
   - Possible implementation approach

### Code Contributions

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes**
4. **Test your changes**
   ```bash
   pytest tests/ -v
   ```
5. **Commit with clear messages**
   ```bash
   git commit -m "Add: Brief description of changes"
   ```
6. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```
7. **Create a Pull Request**

## 📝 Code Style

- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings to functions and classes
- Keep functions focused and single-purpose
- Write descriptive variable names

### Example

```python
def calculate_resolution_rate(days: int = 7) -> float:
    """
    Calculate resolution rate over specified time period.

    Args:
        days: Number of days to look back (default: 7)

    Returns:
        Resolution rate as percentage (0-100)
    """
    # Implementation
    pass
```

## 🧪 Testing

- Add tests for new features
- Ensure all tests pass before submitting PR
- Aim for >80% code coverage

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## 📚 Documentation

- Update README.md if adding major features
- Add docstrings to new functions/classes
- Update relevant docs in `docs/` directory
- Include code examples where helpful

## 🔀 Pull Request Process

1. Update the README.md with details of changes if needed
2. Update documentation
3. Add tests for new functionality
4. Ensure all tests pass
5. Request review from maintainers
6. Address review feedback
7. Merge once approved

## 🌟 Areas for Contribution

### High Priority
- [ ] Conversation memory/context tracking
- [ ] Multi-language support
- [ ] Advanced analytics and reporting
- [ ] Integration tests
- [ ] Performance optimization

### Medium Priority
- [ ] Additional LLM provider support (Anthropic, Cohere)
- [ ] Voice interface integration
- [ ] SMS/WhatsApp integration
- [ ] Custom theming for dashboards
- [ ] Export functionality for reports

### Low Priority
- [ ] Alternative vector databases (Pinecone, Weaviate)
- [ ] Mobile-responsive improvements
- [ ] Dark mode for dashboards
- [ ] Additional example datasets

## 💬 Questions?

- Open a [Discussion](../../discussions)
- Reach out to maintainers
- Check existing documentation

## 📜 Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Follow open source best practices

Thank you for contributing! 🎉
