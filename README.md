## NBKI uploader (GUTDF 7.0)

Проект реализует полный цикл обмена с НБКИ без контейнеров:

- загрузка XML
- XSD-валидация (Банк России)
- подпись CAdES-T (DER, detached `.sig`)
- ZIP-пакет (XML + SIG + опц. `mchd.zip`)
- шифрование ZIP на сертификат НБКИ (`.zip.p7m`)
- передача в НБКИ
- получение/обработка Ticket1 и Ticket2
- хранение истории и аудита в PostgreSQL

## 1) Подготовка Ubuntu (без Docker)

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3-pip postgresql postgresql-contrib
```

CryptoPro должен быть установлен и доступен в:

```text
/opt/cprocsp/bin/amd64
```

Проверки:

```bash
/opt/cprocsp/bin/amd64/csptest -keyset -enum_cont -verifycontext -fqcn
/opt/cprocsp/bin/amd64/certmgr -list
```

## 2) Сертификаты и XSD в проекте

В репозитории используются каталоги:

- `XSD/` — XSD-схемы Банка России
- `CERT/` — сертификаты НБКИ/тестовые сертификаты

При необходимости импортируйте сертификаты в CryptoPro (пример):

```bash
/opt/cprocsp/bin/amd64/certmgr -inst -file "/полный/путь/к/CERT/xxx.cer"
```

## 3) PostgreSQL

Создать БД и пользователя:

```bash
sudo -u postgres psql -c "CREATE USER nbki WITH PASSWORD 'nbki';"
sudo -u postgres psql -c "CREATE DATABASE nbki OWNER nbki;"
```

## 4) Настройка приложения

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -U pip
pip install -e .
cp .env.example .env
```

Отредактировать `.env` (обязательно):

- `DATABASE_URL=postgresql+psycopg://nbki:nbki@localhost:5432/nbki`
- `CPROCSP_BIN_DIR=/opt/cprocsp/bin/amd64`
- `CRYPTCP_PATH=/opt/cprocsp/bin/amd64/cryptcp`
- `BR_XSD_PATH=/home/nikita/nbki-uploader-update/XSD/Main.xsd`
- `SIGN_CERT_THUMBPRINT=...` или `SIGN_CONTAINER=...`
- `NBKI_ENC_CERT_THUMBPRINT=...`
- для `.p7m` квитанций: `TICKET_DECRYPT_THUMBPRINT=...` или `TICKET_DECRYPT_CONTAINER=...`

Для транспорта НБКИ:

- `NBKI_UPLOAD_URL=https://reports.demo.nbki.ru/inout/cgi-bin/uploadvb.cgi` (тест)
- `NBKI_BASE_URL=https://reports.demo.nbki.ru/inout/cgi-bin/`
- `NBKI_UPLOAD_PATHNM=uploadGUTDF`
- `NBKI_TICKET_PREFIX=outGUTDF`
- `NBKI_TLS_CERT=...`, `NBKI_TLS_KEY=...`, `NBKI_TLS_CA_BUNDLE=...`

## 5) Миграции и запуск

```bash
. .venv/bin/activate
alembic upgrade head
uvicorn nbki_uploader.app:app --host 0.0.0.0 --port 8000
```

UI:

- [http://localhost:8000](http://localhost:8000)

## 6) Порядок работы в UI

1. Загрузить XML
2. Нажать `Сформировать пакет (SIG+ZIP)` (выполняется XSD-валидация)
3. Нажать `Зашифровать ZIP -> P7M`
4. Нажать `Отправить в НБКИ`
5. Нажать `Получить + обработать Ticket 1`
6. После положительного Ticket1 — `Получить + обработать Ticket 2`

## 7) Ручная проверка CryptoPro контура

```bash
# Подпись
/opt/cprocsp/bin/amd64/cryptcp -sign -detached -der -cades -t \
  -thumbprint "<SIGN_CERT_THUMBPRINT>" \
  -in report.xml -out report.xml.sig

# ZIP готовится приложением либо вручную (xml + sig)

# Шифрование
/opt/cprocsp/bin/amd64/cryptcp -encr -der \
  -thumbprint "<NBKI_ENC_CERT_THUMBPRINT>" \
  -in report.zip -out report.zip.p7m

# Отправка
curl \
  -F "file=@report.zip.p7m" \
  -F "pathnm=uploadGUTDF" \
  https://reports.demo.nbki.ru/inout/cgi-bin/uploadvb.cgi
```
 
