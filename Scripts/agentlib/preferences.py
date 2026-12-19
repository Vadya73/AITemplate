"""Project-owned defaults, separate from executable checks and the release payload."""

import json
import os
import tempfile
import unicodedata
from pathlib import Path


QUESTIONS = {
    "language": ("Reply language (name or tag)", "auto", ()),
    "docs_language": ("Language for new project documentation (name or tag)", "en", ()),
    "detail": ("How detailed should replies be?", "brief", ("brief", "standard", "detailed")),
    "tests": ("When should the agent write or update tests?", "behavior", ("behavior", "when-useful", "on-request")),
    "verification": ("Which checks should normally run after changes?", "risk-based", ("risk-based", "fast", "full")),
    "planning": ("When should the agent share a plan?", "complex", ("complex", "always", "on-request")),
    "dependencies": ("How should new dependencies be handled?", "ask", ("ask", "follow-project", "avoid")),
    "analysis": ("Code analysis mode", "balanced", ("lightweight", "balanced", "advanced", "custom")),
}


PROMPTS = {
    "analysis": ("Code analysis mode", "Как анализировать код?"),
    "language": ("Reply language", "На каком языке со мной общаться?"),
    "docs_language": ("Language for new project docs", "На каком языке писать новую документацию проекта?"),
    "detail": ("Reply detail", "Насколько подробно отвечать?"),
    "tests": ("When should I add or update tests?", "Когда писать или обновлять тесты?"),
    "verification": ("Which existing checks should I run?", "Какие существующие проверки запускать?"),
    "planning": ("When should I share a plan?", "Когда показывать план работы?"),
    "dependencies": ("How should I handle new dependencies?", "Как поступать с новыми зависимостями?"),
}
LABELS = {
    "lightweight": ("Lightweight", "Базовый"), "balanced": ("Balanced", "Сбалансированный"),
    "advanced": ("Advanced", "Расширенный"), "custom": ("Custom", "Свой вариант"),
    "en": ("English", "Английский"), "ru": ("Russian", "Русский"), "other": ("Other", "Другой"),
    "brief": ("Brief", "Кратко"), "standard": ("Standard", "Обычно"), "detailed": ("Detailed", "Подробно"),
    "behavior": ("When behavior changes", "При изменении поведения"),
    "when-useful": ("When useful", "По необходимости"), "on-request": ("Only on request", "Только по запросу"),
    "risk-based": ("Based on risk", "По риску изменения"), "fast": ("Fast", "Быстрые"), "full": ("Full", "Полные"),
    "complex": ("For complex tasks", "Для сложных задач"), "always": ("Always", "Всегда"),
    "ask": ("Ask first", "Сначала спросить"), "follow-project": ("Follow project rules", "По правилам проекта"),
    "avoid": ("Avoid adding", "Избегать добавления"),
}


def ask(key, current, russian, first=False):
    lang = int(russian)
    options = QUESTIONS[key][2] or ("en", "ru", "other")
    title = "Reply language / Язык общения" if first else PROMPTS[key][lang]
    print(title)
    labels = [" / ".join(LABELS[v]) if first else LABELS[v][lang] for v in options]
    for i, label in enumerate(labels, 1):
        print(f"  {i}. {label}")
    default = str(options.index(current) + 1) if current in options else current
    while True:
        answer = input(f"[{default}] " if default else "> ").strip()
        if not answer and current:
            return current
        for i, option in enumerate(options, 1):
            if answer.casefold() in {str(i), option, *(v.casefold() for v in LABELS[option])}:
                if option != "other":
                    return option
                custom = input("Язык / Language: " if first else ("Введите язык: " if russian else "Language: "))
                try:
                    return validate(key, custom.strip())
                except ValueError:
                    break
        print("Выберите вариант по номеру." if russian else "Select a valid option by number.")


def validate(name, value):
    options = QUESTIONS[name][2]
    if not options and isinstance(value, str):
        value = value.strip()
        for code in ("en", "ru"):
            if value.casefold() in {code, *(v.casefold() for v in LABELS[code])}:
                return code
    if not isinstance(value, str) or not (value in options if options else
            1 <= len(value) <= 48 and value[0].isalpha() and
            all(ch.isalpha() or unicodedata.category(ch).startswith("M") or ch in " -'" for ch in value)
            and value.casefold() not in ("other", "другой")):
        raise ValueError(f"Invalid {name}. Expected {', '.join(options) or 'a language name or tag'}")
    return value


def read(root):
    path = Path(root) / ".agent/preferences.json"
    if path.is_symlink():
        raise ValueError("Preferences must be a regular project file")
    if not path.exists():
        return {}
    values = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(values, dict) or set(values) - QUESTIONS.keys():
        raise ValueError("Unexpected preferences format. Review .agent/preferences.json")
    return {key: validate(key, value) for key, value in values.items()}


def initialize(root, answers=None, *, interactive=False, show=False):
    path = Path(root) / ".agent/preferences.json"
    if not path.parent.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("Preferences directory outside project")
    current = read(root)
    values = {}
    for key, (_, default, _) in QUESTIONS.items():
        value = (answers or {}).get(key, current.get(key, default))
        if interactive:
            first = key == "language"
            value = ask(key, "" if first and value == "auto" else value,
                        values.get("language", "").casefold().split("-")[0] == "ru", first)
        values[key] = validate(key, value)
    data = json.dumps(values, indent=2) + "\n"
    if show:
        print("Saved preferences" if current else "Defaults (not saved)")
        print(data, end="")
        return
    if values != current or not path.exists():
        if (Path(root) / "template.json").exists() and not (path.parent / "template-lock.json").exists():
            raise ValueError("Initialize the installed project, not the template source")
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            handle.write(data.encode("utf-8"))
        try:
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    if interactive and values["language"].casefold().split("-")[0] == "ru":
        print("Настройки проекта сохранены в .agent/preferences.json")
    else:
        print("Project preferences saved in .agent/preferences.json")


def configure(parser):
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--show", action="store_true", help="Display effective defaults without writing")
    mode.add_argument("--defaults", action="store_true", help="Fill missing values without prompting")
    for key, (question, _, options) in QUESTIONS.items():
        parser.add_argument("--" + key.replace("_", "-"), choices=options or None, help=question)


def dispatch(root, args):
    answers = {key: getattr(args, key) for key in QUESTIONS if getattr(args, key) is not None}
    if answers and (args.show or args.defaults):
        raise ValueError("Use settings separately from --show or --defaults")
    initialize(root, answers, interactive=not (answers or args.defaults or args.show), show=args.show)
    return 0
