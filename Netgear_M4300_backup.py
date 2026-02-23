import pexpect
from datetime import datetime
import time
import sys

# =========================
# KONFIGURACJA SWITCHA
# =========================
#host = "10.0.0.101"       # IP switcha
#username = "admin"
#password = "passw0rd!"

host = sys.argv[1]
username = sys.argv[2]
password = sys.argv[3]
filename = sys.argv[4]
# =========================
# URUCHOMIENIE SESJI SSH
# =========================
#child = pexpect.spawn(f"ssh {username}@{host}", timeout=30)

#jumphost = sys.argv[4]

child = pexpect.spawn(
    f"ssh {username}@{host}",
    timeout=60
)


# Obsługa pierwszego połączenia (nieznany klucz SSH)
i = child.expect([r"Are you sure you want to continue connecting", r"assword:"], timeout=30)
if i == 0:
    child.sendline("yes")
    child.expect("assword:", timeout=30)

# Wysyłamy hasło
child.sendline(password)

# =========================
# PROMPTY SWITCHA
# =========================
# uniwersalny regex dla prompta M4300: (SSW-SW-01) > lub (SSW-SW-01) #
prompt_regex = r"\([^\)]+\) [>#]"

# Czekamy na user prompt
child.expect(prompt_regex)

# Wchodzimy w tryb enable
child.sendline("enable")
child.expect(prompt_regex)

# Wyłączamy paginację (czasem działa)
child.sendline("terminal datadump")
child.expect(prompt_regex, timeout=10)
child.sendline("no page")
child.expect(prompt_regex, timeout=10)

# =========================
# START KOMENDY SHOW RUNNING-CONFIG
# =========================
child.sendline("show running-config")

output = ""
while True:
    try:
        # Oczekiwanie na paginację lub koniec komendy
        i = child.expect([r"--More--", r"or \(q\)uit", prompt_regex, pexpect.EOF], timeout=5)

        # Dodajemy dane przed match (czyli rzeczywistą konfigurację)
        output += child.before.decode("utf-8", errors="ignore")

        if i == 0 or i == 1:
            # Jeżeli paginacja, wciskamy spację
            child.send(" ")
        else:
            # Prompt końcowy lub EOF – nie dodajemy child.after, aby nie zapisać końcowego prompta
            break

    except pexpect.TIMEOUT:
        # jeśli brak nowych danych przez timeout, kończymy
        break

# =========================
# CZYSZCZENIE OUTPUTU
# =========================
lines = output.splitlines()
clean_lines = []

for line in lines:
    line = line.replace("\r", "")  # usuwa ^M
    if "--More--" in line or "or (q)uit" in line:
        continue  # pomijamy linie paginacji
    clean_lines.append(line)

output_clean = "\n".join(clean_lines)

# =========================
# ZAPIS DO PLIKU
# =========================
now = datetime.now().strftime("%Y-%m-%d_%H-%M")
#filename = f"m4300_backup_{now}.cfg"

with open(filename, "w") as f:
    f.write(output_clean)

print(f"Backup zapisany do pliku")

child.close()

