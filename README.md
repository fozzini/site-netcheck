# Site network check

🇬🇧 Checks every device of a site from one inventory file and writes a report with the faults first.

🇫🇷 Contrôle tous les équipements d'un site à partir d'un fichier d'inventaire et écrit un rapport, pannes en premier.

## Use

Python 3.10 or later, no dependency.

Copy `inventory.example.json`, enter your devices, then:

```bash
python netcheck.py inventory.json -o report.md
```

The report separates a host that answers with its port closed, a host that does not answer and a name that does not resolve.

## Tests

```bash
pip install pytest
pytest
```

## Limits

TCP only. Use it on networks you are authorised to test.

## Next

- Comparison with the previous report
- PDF report

## Author

Florian Foezon, field service engineer (radar, naval communications, networks) · [foezon.com](https://foezon.com)

Licence [MIT](LICENSE)
