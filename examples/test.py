

from pathlib import Path


str = "workflow/session_id/report.md"
print(str.lstrip('/'))
path = Path(str).resolve()
parts = path.parts
for index in range(len(parts)):
  print(parts[index])