# Contributing to Pantheon

Thank you for your interest in contributing to Pantheon! This document provides guidelines for contributing to the project.

## Quick Links

- [Code of Conduct](#code-of-conduct)
- [How to Contribute](#how-to-contribute)
- [Documentation Style](#documentation-style)
- [Development Workflow](#development-workflow)
- [提交指南（中文）](#提交指南中文)

---

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment. We expect all contributors to:

- Be respectful and constructive
- Welcome newcomers and different perspectives
- Focus on what is best for the community
- Show empathy towards other community members

---

## How to Contribute

### Reporting Issues

If you find a bug or have a suggestion:

1. Search existing issues to avoid duplicates
2. Create a clear, descriptive issue title
3. Provide detailed steps to reproduce (if applicable)
4. Include relevant context (OS, Hermes version, etc.)

### Pull Requests

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/your-feature`
3. **Make** your changes following the guidelines below
4. **Test** your changes if applicable
5. **Submit** a pull request with a clear description

### What We Accept

- Documentation improvements and corrections
- Bug fixes
- New Deity templates
- Script improvements
- Example configurations
- Translation contributions (see 中文指南 below)

---

## Documentation Style

When modifying documentation, maintain consistency with the existing style:

### Path Conventions

- Use `$PANTHEON_ROOT` for workspace paths
- Use `$HOME` for home directory paths
- **Never** hardcode absolute paths like `/Users/yourname/`

### Placeholder Format

- Use `<your-...>` format for user-specific placeholder values
  - ✅ `~/.hermes/profiles/<deity-name>/.env`
  - ❌ `~/.hermes/profiles/dzambhala/.env`

### Model References

- Keep specific model names as **examples only**, never as defaults
- Reference `model-policy.md` for current recommended defaults

### Document Hierarchy

Follow the four-level hierarchy when adding documentation:

| Level | Document | Purpose |
|-------|----------|---------|
| 1 | `monad.md` | Absolute ground truth (one sentence) |
| 2 | `pantheon.md` | System definition and operation |
| 3 | `deity.md` | Each Deity's mandate and domain |
| 4 | `SOUL.md` | Hermes gateway persona |

---

## Development Workflow

### Local Development

```bash
# Clone your fork
git clone https://github.com/<your-fork>/pantheon.git
cd pantheon

# Create a branch for your contribution
git checkout -b feature/your-feature

# Make changes, then test locally
# (Add any local testing steps here)

# Commit with a clear message
git commit -m "description of your changes"

# Push to your fork
git push origin feature/your-feature

# Open a Pull Request
```

### Pre-commit Checklist

Before submitting a PR, ensure:

- [ ] No hardcoded personal paths (`/Users/yourname/`)
- [ ] No API keys or tokens hardcoded
- [ ] Placeholders use `<your-...>` format
- [ ] Documentation follows existing style
- [ ] New files include appropriate templates
- [ ] No sensitive data in changes

---

## Commit Messages

Use clear, concise commit messages:

- **Good**: `Add Deity creation template for new archetypes`
- **Bad**: `update`, `fix stuff`, `changes`

---

## Questions?

If you have questions about contributing:

1. Check existing documentation in `SETUP.md`
2. Review existing issues and PRs
3. Open a discussion issue

---

## 提交指南（中文）

欢迎贡献 Pantheon 项目！如果您使用中文，请遵循以下指南：

### 提交内容

- 文档改进（英文为主）
- Bug 修复
- 新功能模板
- 脚本改进

### 注意事项

- 使用 `$PANTHEON_ROOT` 而非硬编码路径
- 使用 `<your-...>` 格式的占位符
- 遵循文档层级结构

### 提交流程

1. Fork 仓库
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 修改并提交
4. 提交 Pull Request

---

## License

By contributing to Pantheon, you agree that your contributions will be licensed under the MIT License — see the [LICENSE](LICENSE) file for details.