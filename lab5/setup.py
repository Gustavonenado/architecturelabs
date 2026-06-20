"""
setup.py — створює структуру папок і розкладає файли по місцях.
Запустіть один раз: python setup.py
"""
import os
import shutil

# Створюємо папки
dirs = [
    "modules/core/domain",
    "modules/core/application",
    "modules/core/infrastructure",
    "modules/analytics/domain",
    "modules/analytics/application",
    "modules/analytics/infrastructure",
    "modules/analytics/acl",
    "shared",
    "presentation",
    "tests",
    "docs/analysis",
]
for d in dirs:
    os.makedirs(d, exist_ok=True)
    open(d + "/__init__.py", "w").close()

for d in ["modules", "modules/core", "modules/analytics"]:
    open(d + "/__init__.py", "w").close()

print("Папки створено")

# Копіюємо файли по місцях
# Спочатку читаємо вміст файлів що є
def read(f):
    try:
        return open(f, encoding="utf-8").read()
    except:
        return None

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)
    print("  ->", path)

# main.py -> presentation/main.py
if read("main.py"):
    write("presentation/main.py", read("main.py"))

# events.py -> shared/events.py
if read("events.py"):
    write("shared/events.py", read("events.py"))

# event_bus.py -> shared/event_bus.py
if read("event_bus.py"):
    write("shared/event_bus.py", read("event_bus.py"))

# models.py -> modules/analytics/domain/models.py
if read("models.py"):
    write("modules/analytics/domain/models.py", read("models.py"))

# translator.py -> modules/analytics/acl/translator.py
if read("translator.py"):
    write("modules/analytics/acl/translator.py", read("translator.py"))

# repository.py -> modules/analytics/infrastructure/repository.py
if read("repository.py"):
    write("modules/analytics/infrastructure/repository.py", read("repository.py"))

# test_modules.py -> tests/test_modules.py
if read("test_modules.py"):
    write("tests/test_modules.py", read("test_modules.py"))

# lab5.md -> docs/analysis/lab5.md
if read("lab5.md"):
    write("docs/analysis/lab5.md", read("lab5.md"))

# service.py — є два: core і analytics
# Визначаємо який який за вмістом
svc = read("service.py")
if svc:
    if "CoreService" in svc:
        write("modules/core/application/service.py", svc)
    elif "AnalyticsService" in svc:
        write("modules/analytics/application/service.py", svc)

# public_api.py — теж два
pub = read("public_api.py")
if pub:
    if "CreateTaskRequest" in pub:
        write("modules/core/public_api.py", pub)
    else:
        write("modules/analytics/public_api.py", pub)

print("\nГотово! Тепер перевірте що є в modules/ і запустіть:")
print("  python presentation\\main.py")
