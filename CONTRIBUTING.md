# Contributing to Corrosion Inspection Agent

Thank you for your interest in contributing to the Corrosion Inspection Agent project! This guide will help you get started.

## 🚀 Quick Start for Contributors

1. **Fork and Clone**
   ```bash
   git clone https://github.com/your-username/corrosion-agent.git
   cd corrosion-agent
   ```

2. **Set up Development Environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   ```bash
   cp env.example .env
   # Edit .env with your AWS configuration
   ```

4. **Run Tests**
   ```bash
   make test  # When test suite is implemented
   ```

## 🛠️ Development Workflow

### Setting Up Your Development Environment

1. **Prerequisites**
   - Python 3.9+
   - AWS CLI configured with appropriate permissions
   - Docker (optional, for local testing)
   - Node.js 16+ (if contributing to frontend components)

2. **AWS Resources**
   - Create development S3 buckets
   - Set up SNS topic for notifications
   - Deploy Lambda functions using SAM

3. **Local Development**
   ```bash
   # Start the full development environment
   make run-local
   
   # Or start services individually
   make run-api      # FastAPI server only
   make run-ui       # Streamlit UI only
   ```

### Code Style and Standards

- **Python**: Follow PEP 8, use `black` for formatting
- **JavaScript**: Use ESLint and Prettier
- **Documentation**: Write clear docstrings and comments
- **Commit Messages**: Use conventional commit format

```bash
# Format code before committing
black app/ scripts/
isort app/ scripts/

# Run linting
flake8 app/ scripts/
mypy app/
```

## 🧪 Testing

### Running Tests

```bash
# Unit tests
pytest tests/unit/

# Integration tests (requires AWS resources)
pytest tests/integration/

# End-to-end tests
pytest tests/e2e/
```

### Writing Tests

- Write unit tests for all new functions
- Include integration tests for AWS service interactions
- Add end-to-end tests for complete user workflows

Example test structure:
```python
def test_parse_pdf_tool():
    """Test PDF parsing functionality"""
    # Arrange
    sample_pdf = create_sample_pdf()
    
    # Act
    result = parse_pdf_tool.lambda_handler(event, context)
    
    # Assert
    assert result['statusCode'] == 200
    assert 'findings' in result
```

## 📦 Component Architecture

### Adding New Lambda Tools

1. Create tool directory: `app/tools/new_tool/`
2. Implement `app.py` with `lambda_handler` function
3. Add `requirements.txt` and `policy.json`
4. Update SAM template in `infra/template.yaml`
5. Register tool in `app/agent/tools_manifest.json`

### Extending the Agent

1. Update system prompts in `app/agent/prompts/`
2. Modify classification schema if needed
3. Update agent orchestration in `app/agent/run_agent.py`
4. Test with sample data

### UI/API Changes

1. **FastAPI**: Add endpoints in `app/api/main.py`
2. **Streamlit**: Update components in `app/ui/streamlit_app.py`
3. **Authentication**: Extend `app/api/auth.py` if needed

## 🔧 Infrastructure Contributions

### SAM Templates

- Update `infra/template.yaml` for new AWS resources
- Test deployments in development environment
- Document any new parameters or outputs

### Scripts

- All scripts should be idempotent and well-documented
- Include error handling and validation
- Test on both macOS and Linux

## 📋 Contribution Guidelines

### Pull Request Process

1. **Create Feature Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make Changes**
   - Write code following project standards
   - Add tests for new functionality
   - Update documentation

3. **Test Thoroughly**
   - Run all tests locally
   - Test in AWS development environment
   - Verify UI/UX changes

4. **Submit Pull Request**
   - Use descriptive title and description
   - Reference any related issues
   - Include screenshots for UI changes

### Code Review Checklist

- [ ] Code follows project style guidelines
- [ ] Tests are included and passing
- [ ] Documentation is updated
- [ ] No sensitive information in code
- [ ] AWS resources are properly configured
- [ ] Error handling is implemented
- [ ] Performance impact is considered

## 🐛 Bug Reports

### Before Submitting

1. Check existing issues for duplicates
2. Test with the latest version
3. Reproduce in a clean environment

### Bug Report Template

```markdown
**Describe the Bug**
A clear description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '...'
3. See error

**Expected Behavior**
What you expected to happen.

**Environment**
- OS: [e.g. macOS 12.0]
- Python version: [e.g. 3.9.0]
- AWS Region: [e.g. us-east-1]
- Browser (if UI issue): [e.g. Chrome 96.0]

**Additional Context**
Any other context about the problem.
```

## 💡 Feature Requests

### Before Submitting

1. Check if the feature already exists
2. Consider if it fits the project scope
3. Think about implementation approach

### Feature Request Template

```markdown
**Feature Description**
A clear description of what you want to happen.

**Use Case**
Describe the problem this feature would solve.

**Proposed Solution**
How you envision this feature working.

**Alternatives Considered**
Other approaches you've thought about.

**Additional Context**
Any other context or screenshots.
```

## 🏗️ Architecture Decisions

### Adding New AWS Services

1. Document the use case and benefits
2. Consider cost implications
3. Update IAM policies and roles
4. Add to infrastructure templates
5. Update deployment scripts

### Changing Core Components

1. Discuss in GitHub issues first
2. Consider backward compatibility
3. Update documentation thoroughly
4. Provide migration guide if needed

## 📚 Documentation

### Types of Documentation

1. **Code Documentation**: Docstrings and inline comments
2. **API Documentation**: OpenAPI/Swagger specs
3. **User Documentation**: README and usage guides
4. **Architecture Documentation**: Design decisions and diagrams

### Documentation Standards

- Use clear, concise language
- Include code examples
- Keep diagrams up to date
- Test all instructions

## 🤝 Community

### Getting Help

- **GitHub Issues**: Bug reports and feature requests
- **Discussions**: Questions and general discussion
- **Wiki**: Additional documentation and examples

### Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).

## 📝 License

By contributing to this project, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to the Corrosion Inspection Agent project! 🎉
