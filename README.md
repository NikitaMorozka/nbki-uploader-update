 ## NBKI uploader (GUTDF 7.0)
 
 Этот репозиторий реализует полный конвейер обмена с НБКИ для передачи сведений в формате **GUTDF 7.0**:
 
 - **формирование XML**
 - **валидация по XSD Банка России**
 - **подпись CAdES-T (открепленная, DER)**
 - **упаковка ZIP**
 - **(опционально) добавление МЧД**
 - **шифрование на сертификат НБКИ**
 - **передача через HTTPS с двусторонней аутентификацией (CryptoPro curl)**
 - **получение Ticket 1 / Ticket 2**
 - **хранение истории обмена и журналирование**
 
 ### Требования окружения
 
 - Ubuntu Server 24.04 LTS
 - Python 3.12+
 - PostgreSQL 14+
 - CryptoPro CSP 5.0R3+ и CryptoPro TLS
 
 ### Ручная проверка CryptoPro (до запуска приложения)
 
 Проверка контейнеров:
 
 ```bash
 /opt/cprocsp/bin/amd64/csptest -keyset -enum_cont -verifycontext -fqcn
 ```
 
 Проверка сертификатов:
 
 ```bash
 /opt/cprocsp/bin/amd64/certmgr -list
 ```
 
Подпись (пример, команды могут отличаться в зависимости от версии CryptoPro):

```bash
# report.xml -> report.xml.sig (CAdES-T, открепленная, DER)
/opt/cprocsp/bin/amd64/cryptcp -sign -detached -der -cades -t \
  -thumbprint "<SIGN_CERT_THUMBPRINT>" \
  -in report.xml -out report.xml.sig
```

Шифрование (пример):

```bash
# report.zip -> report.zip.p7m (на сертификат НБКИ)
/opt/cprocsp/bin/amd64/cryptcp -encr -der \
  -thumbprint "<NBKI_ENC_CERT_THUMBPRINT>" \
  -in report.zip -out report.zip.p7m
```

Тестовая отправка (пример):

```bash
curl \
  -F "file=@report.zip.p7m" \
  -F "pathnm=uploadGUTDF" \
  https://reports.demo.nbki.ru/inout/cgi-bin/uploadvb.cgi
```

 ### Запуск (локально)
 
 1) Создать виртуальное окружение и установить зависимости:
 
 ```bash
 python3.12 -m venv .venv
 . .venv/bin/activate
 pip install -U pip
 pip install -e .
 ```
 
 2) Настроить переменные окружения (пример см. `.env.example`).
 
 3) Применить миграции:
 
 ```bash
 alembic upgrade head
 ```
 
 4) Запустить API:
 
 ```bash
 uvicorn nbki_uploader.app:app --host 0.0.0.0 --port 8000
 ```
 
