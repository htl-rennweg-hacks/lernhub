import sys
from build import validate_all
errs = validate_all()
if errs:
    print("FEHLER:\n" + "\n".join(errs)); sys.exit(1)
print("Alles gueltig")
