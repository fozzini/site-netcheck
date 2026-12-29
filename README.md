# Site network check

🇬🇧 Checks every device of a site from one inventory file and writes a report with the faults first.

🇫🇷 Contrôle tous les équipements d'un site à partir d'un fichier d'inventaire et écrit un rapport, pannes en premier.

<p dir="rtl">🇸🇦 يفحص جميع أجهزة الموقع انطلاقًا من ملف جرد واحد، ويكتب تقريرًا تظهر فيه الأعطال أولًا.</p>

## Use

Ubuntu 22.04 or later. Nothing to install: Python 3 comes with Ubuntu.

Copy `inventory.example.json`, enter your devices, then:

```bash
python3 netcheck.py inventory.json -o report.md
```

The report separates a host that answers with its port closed, a host that does not answer and a name that does not resolve.

To see what changed since the last visit, save each result and compare with it next time:

```bash
python3 netcheck.py inventory.json --previous last.json --save last.json -o report.html
```

A report in `.html` can be printed or saved as PDF from the browser.

## Tests

```bash
sudo apt install python3-pytest
python3 -m pytest
```

## Limits

TCP only. Use it on networks you are authorised to test.

## Author

Florian Foezon, field service engineer (radar, naval communications, networks) · [foezon.com](https://foezon.com)

Licence [MIT](LICENSE)
