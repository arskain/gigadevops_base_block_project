## Компоненты

### 1. Backend API (Go)
- REST API для работы с пользователями
- Подключение к PostgreSQL
- Конфигурация через YAML

### 2. Proxy API (Python/Flask)
- Кэширующий прокси для Backend API
- Использует Redis для кэширования
- Flask-based REST API

### 3. Базы данных
- PostgreSQL для хранения данных
- Redis для кэширования

## Файлы

### cache-api.py
```python
from flask import Flask, request, jsonify
import redis
import requests
import yaml
import json

# Load config
with open("config-api.yaml") as f:
    config = yaml.safe_load(f)

app = Flask(__name__)

redis_client = redis.Redis(
    host=config["redis"]["host"],
    port=config["redis"]["port"],
    decode_responses=True
)

BACKEND_URL = config["backend"]["url"]
CACHE_TTL = config["redis"]["ttl"]

@app.route("/user")
def get_user():
    user_id = request.args.get("id")
    if not user_id:
        return jsonify({"error": "missing id"}), 400

    cache_key = f"user:{user_id}"
    cached_data = redis_client.get(cache_key)

    if cached_data:
        return jsonify({
            "cached": True,
            "user": json.loads(cached_data)
        })

    response = requests.get(BACKEND_URL, params={"id": user_id})
    if response.status_code != 200:
        return jsonify({"error": "user not found"}), 404

    user_data = response.json()
    redis_client.setex(cache_key, CACHE_TTL, json.dumps(user_data))

    return jsonify({
        "cached": False,
        "user": user_data
    })

if __name__ == "__main__":
    app.run(
        host=config["server"]["host"],
        port=config["server"]["port"]
    )
```

### config.yaml
```yaml
	   server:
  host: "0.0.0.0"
  port: 5000

backend:
  url: "http://10.10.10.10:8080/user"

redis:
  host: "127.0.0.1"
  port: 6379
  ttl: 300
```

### config-backend.yaml
```ini
	server:
	  port: 8080
	database:
	  host: "127.0.0.1"
	  port: 5432
	  user: "postgres"
	  password: "12345"
	  name: "test"
	  sslmode: "disable"
```

### backend-api.go
```go
	   package main

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"

	_ "github.com/lib/pq"
	"gopkg.in/yaml.v3"
)

type Config struct {
	Server struct {
		Port int `yaml:"port"`
	} `yaml:"server"`
	Database struct {
		Host     string `yaml:"host"`
		Port     int    `yaml:"port"`
		User     string `yaml:"user"`
		Password string `yaml:"password"`
		Name     string `yaml:"name"`
		SSLMode  string `yaml:"sslmode"`
	} `yaml:"database"`
}

type User struct {
	ID   int    `json:"id"`
	Name string `json:"name"`
	Age  int    `json:"age"`
}

func main() {
	cfg := loadConfig("config-backend.yaml")

	dsn := fmt.Sprintf(
		"host=%s port=%d user=%s password=%s dbname=%s sslmode=%s",
		cfg.Database.Host,
		cfg.Database.Port,
		cfg.Database.User,
		cfg.Database.Password,
		cfg.Database.Name,
		cfg.Database.SSLMode,
	)

	db, err := sql.Open("postgres", dsn)
	if err != nil {
		log.Fatal(err)
	}

	if err = db.Ping(); err != nil {
		log.Fatal(err)
	}

	http.HandleFunc("/user", func(w http.ResponseWriter, r *http.Request) {
		id := r.URL.Query().Get("id")
		if id == "" {
			http.Error(w, "missing id", http.StatusBadRequest)
			return
		}

		var u User
		row := db.QueryRow("SELECT id, name, age FROM users WHERE id=$1", id)
		err := row.Scan(&u.ID, &u.Name, &u.Age)
		if err != nil {
			http.Error(w, "user not found", http.StatusNotFound)
			return
		}

		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(u)
	})

	addr := fmt.Sprintf("0.0.0.0:%d", cfg.Server.Port)
	log.Println("Backend API listening on", addr)
	log.Fatal(http.ListenAndServe(addr, nil))
}

func loadConfig(path string) Config {
	data, err := os.ReadFile(path)
	if err != nil {
		log.Fatal(err)
	}

	var cfg Config
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		log.Fatal(err)
	}
	return cfg
}
```

### proxy.service
```ini
[Unit]
Description=Proxy API Service
After=network.target redis.service

[Service]
Type=simple
ExecStart=/opt/proxy/venv/bin/python /opt/proxy/cache-api.py
WorkingDirectory=/opt/proxy
Restart=always
User=root

[Install]
WantedBy=multi-user.target
```

### backend.service
```
[Unit]
Description=Go Backend API
After=network.target postgresql.service

[Service]
ExecStart=/usr/local/bin/backend
WorkingDirectory=/etc/backend
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### users.csv
```csv
name,age,email
John Doe,30,john.doe@examle.com
Jane Switch,25,jane.smith@examle.com
Bob Johnson,40,bob.johnson@examle.com
Alice Brown,28,alice.brown@example.com
Charlie Davis,35,charlie.davis@examle.com
Eva Wilson,22,eva.wilson@examle.com
George Harris,45,george.harris@examle.com
Linda Clark,33,linda.clark@examle.com
Michael Lewis,29,michael.lewis@examle.com
Sarah Young,31,sarah.young@examle.com
David Hall,37,david.hall@examle.com
Olivia Allen,24,olivia.allen@examle.com
James Wright,50,james.wright@examle.com
Emily King,27,emily.king@examle.com
Daniel Scott,32,daniel.scott@examle.com
Sophia Adams,26,sophia.adams@examle.com
Matthew Baker,39,matthew.baker@examle.com
Grace Nelson,23,gace.nelson@examle.com
Anthony Hill,41,anthony.hill@examle.com
Isabella Rivera,21,isabella.rivera@examle.com
```

## Документация

## Шаг 1. Настройка межсетевого взаимодействия между виртуальными машинами в Virtual Box
1. Добавляем адаптеры Internal Network обоим машинам
	1. VirtualBox → Settings → Network → Adapter 1
2. Настройка второй ВМ на Cent OS 9 Stream
	1. `ip a` - для того, чтобы узнать интерфейсы
	2. Настраиваем статический IP
		1. sudo nmcli con show
	3. Найти имя подключения (например `enp0s8`)
		1. Если нету нужного, то создать
			1. `sudo nmcli con add type ethernet ifname enp0s8 con-name enp0s8`
		2. ```bash
		   sudo nmcli con mod "enp0s8" \
			ipv4.method manual \
			ipv4.addresses 10.10.10.20/24 \
			connection.autoconnect yes
		   ```
	4. Применяем
		1. `sudo nmcli con up "enp0s8"`
	5. Проверка
		1. `ping 10.10.10.10`
3. Настройка первой ВМ на Ubuntu 24.04.3
	1. Открыть netplan
		1. ```
		   network:
				version: 2
			  ethernets:
			    enp0s3:
			      dhcp4: true
			    enp0s8:
			      addresses:
			        - 10.10.10.10/24
		   ```
		2. Сохранить и применить
			1. `sudo netplan apply`
	2. Проверки
		1. Выход в интернет
			1. `ping -c 3 8.8.8.8`
		2. Связь с CentOS
			1. `ping 10.10.10.20`

## Шаг 2. Настройка Redis (ТОЛЬКО локально)
1. `sudo nano /etc/redis/redis.conf`
2. Проверить и исправить
	1. ```
	   bind 127.0.0.1
		protected-mode yes
		port 6379
	   ```
3. Запуск и автозапуск:
	1. ```bash
	   sudo systemctl enable --now redis
		sudo systemctl status redis
	   ```
4. Проверка
	1. `redis-cli ping`

## Шаг 3. Установка Python и окружения
1. Устанавливаем Python и инструменты
	1. `sudo dnf install -y python3 python3-pip`
	2. `pip install --upgrade virtualenv`
2. Создаём директорию прокси
	1. `sudo mkdir -p /opt/proxy`
	2. `sudo chown -R $USER:$USER /opt/proxy`
	3. Создать файлы
		1. nano /opt/proxy/cache-api.py
			1. ```python
	   from flask import Flask, request, jsonify
import redis
import requests
import yaml
import json

# Load config
with open("config-api.yaml") as f:
    config = yaml.safe_load(f)

app = Flask(__name__)

redis_client = redis.Redis(
    host=config["redis"]["host"],
    port=config["redis"]["port"],
    decode_responses=True
)

BACKEND_URL = config["backend"]["url"]
CACHE_TTL = config["redis"]["ttl"]

@app.route("/user")
def get_user():
    user_id = request.args.get("id")
    if not user_id:
        return jsonify({"error": "missing id"}), 400

    cache_key = f"user:{user_id}"
    cached_data = redis_client.get(cache_key)

    if cached_data:
        return jsonify({
            "cached": True,
            "user": json.loads(cached_data)
        })

    response = requests.get(BACKEND_URL, params={"id": user_id})
    if response.status_code != 200:
        return jsonify({"error": "user not found"}), 404

    user_data = response.json()
    redis_client.setex(cache_key, CACHE_TTL, json.dumps(user_data))

    return jsonify({
        "cached": False,
        "user": user_data
    })

if __name__ == "__main__":
    app.run(
        host=config["server"]["host"],
        port=config["server"]["port"]
    )
			```
		2. nano /opt/proxy/config-api.yaml
			1. ```yaml
	   server:
  host: "0.0.0.0"
  port: 5000

backend:
  url: "http://10.10.10.10:8080/user"

redis:
  host: "127.0.0.1"
  port: 6379
  ttl: 300
			   ```
3. Создаём virtualenv
	1. `cd /opt/proxy`
	2. `python3 -m venv venv`
	3. Устанавливаем зависимости
		1. `/opt/proxy/venv/bin/pip install flask redis requests pyyaml`

## ШАГ 4. Проверка proxy вручную
1. `/opt/proxy/venv/bin/python /opt/proxy/cache-api.py`
2. `curl http://127.0.0.1:5000/user?id=5`
3. Если backend доступен — будет JSON. Если нет — ошибка `connection refused` (нормально, проверим позже)

## ШАГ 5. systemd-сервис proxy (CentOS)
1. `sudo nano /etc/systemd/system/proxy.service`
	1. ```ini
   [Unit]
Description=Proxy API Service
After=network.target redis.service

[Service]
Type=simple
ExecStart=/opt/proxy/venv/bin/python /opt/proxy/cache-api.py
WorkingDirectory=/opt/proxy
Restart=always
User=root

[Install]
WantedBy=multi-user.target
	   ```
2. Запуск
	1. ```bash
	   sudo systemctl daemon-reload
	   sudo systemctl enable --now proxy
	   sudo systemctl status proxy
	   ```

## ШАГ 6. Firewall
1. CentOS использует **firewalld**, а не iptables напрямую.
	1. ```bash
	   sudo firewall-cmd --permanent --add-port=5000/tcp
	   sudo firewall-cmd --reload
	   ```

2. Разрешаем backend ТОЛЬКО для proxy
	1. ```bash
	   sudo ufw reset
		sudo ufw default deny incoming
		sudo ufw default allow outgoing
		
		sudo ufw allow from 10.10.10.20 to any port 8080 proto tcp
		sudo ufw allow ssh
		
		sudo ufw enable
	   ```

## ШАГ 7. Подготовка окружения (Ubuntu 24.04)
1. Установим базовые утилиты:
	sudo apt install -y \
	  curl \
	  git \
	  unzip \
	  build-essential \
	  python3 \
	  python3-pip
## ШАГ 8. Установка и настройка PostgreSQL 15+
1. Установка PostgreSQL
	sudo apt install postgresql
2. Запуск и автозапуск
	sudo systemctl enable postgresql
	sudo systemctl start postgresql
	sudo systemctl status postgresql
3. Создание базы и таблицы
	1. sudo -u postgres psql
	2. CREATE DATABASE test;
	\c test
	3. CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50),
    age INT,
    email VARCHAR(100)
	);
4. Проверка
	1. \d users
5. Выходим
	1. \q
6. Подготовка CSV с данными (20 записей)
	1. mkdir -p ~/project/db
	2. nano ~/project/db/users.csv
	3. name,age,email
	John Doe,30,john.doe@example.com
	Jane Switch,25,jane.smith@example.com
	Bob Johnson,40,bob.johnson@example.com
	Alice Brown,28,alice.brown@example.com
	Charlie Davis,35,charlie.davis@example.com
	Eva Wilson,22,eva.wilson@example.com
	George Harris,45,george.harris@example.com
	Linda Clark,33,linda.clark@example.com
	Michael Lewis,29,michael.lewis@example.com
	Sarah Young,31,sarah.young@example.com
	David Hall,37,david.hall@example.com
	Olivia Allen,24,olivia.allen@example.com
	James Wright,50,james.wright@example.com
	Emily King,27,emily.king@example.com
	Daniel Scott,32,daniel.scott@example.com
	Sophia Adams,26,sophia.adams@example.com
	Matthew Baker,39,matthew.baker@example.com
	Grace Nelson,23,gace.nelson@example.com
	Anthony Hill,41,anthony.hill@example.com
	Isabella Rivera,21,isabella.rivera@example.com
7. Загрузка CSV в PostgreSQL
	1. sudo -u postgres psql test
	2. \copy users(name,age,email) FROM '/home/<ТВОЙ_ПОЛЬЗОВАТЕЛЬ>/project/db/users.csv' CSV HEADER;
	3. Для исправления ошибки с permission denied
		1. cp ~/project/db/users.csv /tmp/users.csv
		2. ls -l /tmp/users.csv
		3. sudo -u postgres psql test
		4. \copy users(name,age,email) FROM '/tmp/users.csv' CSV HEADER;
8. Проверка
	1. SELECT * FROM users WHERE id = 5;
## ШАГ 9. Backend API (Go)
1. Установка Go
	1. sudo apt install golang
2. Структура backend
	1. mkdir -p ~/project/backend
	2. cd ~/project/backend
3. В этом каталоге будут
	1. backend/
	├── backend-api.go
	├── config-backend.yaml
4. Конфигурация backend
	1. nano config-backend.yaml
	2. ```ini
	   server:
	  port: 8080
	database:
	  host: "127.0.0.1"
	  port: 5432
	  user: "postgres"
	  password: "12345"
	  name: "test"
	  sslmode: "disable"
	   ```
5. Backend API (Go-код)
	1. nano backend-api.go
	2. ```go
	   package main

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"

	_ "github.com/lib/pq"
	"gopkg.in/yaml.v3"
)

type Config struct {
	Server struct {
		Port int `yaml:"port"`
	} `yaml:"server"`
	Database struct {
		Host     string `yaml:"host"`
		Port     int    `yaml:"port"`
		User     string `yaml:"user"`
		Password string `yaml:"password"`
		Name     string `yaml:"name"`
		SSLMode  string `yaml:"sslmode"`
	} `yaml:"database"`
}

type User struct {
	ID   int    `json:"id"`
	Name string `json:"name"`
	Age  int    `json:"age"`
}

func main() {
	cfg := loadConfig("config-backend.yaml")

	dsn := fmt.Sprintf(
		"host=%s port=%d user=%s password=%s dbname=%s sslmode=%s",
		cfg.Database.Host,
		cfg.Database.Port,
		cfg.Database.User,
		cfg.Database.Password,
		cfg.Database.Name,
		cfg.Database.SSLMode,
	)

	db, err := sql.Open("postgres", dsn)
	if err != nil {
		log.Fatal(err)
	}

	if err = db.Ping(); err != nil {
		log.Fatal(err)
	}

	http.HandleFunc("/user", func(w http.ResponseWriter, r *http.Request) {
		id := r.URL.Query().Get("id")
		if id == "" {
			http.Error(w, "missing id", http.StatusBadRequest)
			return
		}

		var u User
		row := db.QueryRow("SELECT id, name, age FROM users WHERE id=$1", id)
		err := row.Scan(&u.ID, &u.Name, &u.Age)
		if err != nil {
			http.Error(w, "user not found", http.StatusNotFound)
			return
		}

		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(u)
	})

	addr := fmt.Sprintf("0.0.0.0:%d", cfg.Server.Port)
	log.Println("Backend API listening on", addr)
	log.Fatal(http.ListenAndServe(addr, nil))
}

func loadConfig(path string) Config {
	data, err := os.ReadFile(path)
	if err != nil {
		log.Fatal(err)
	}

	var cfg Config
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		log.Fatal(err)
	}
	return cfg
}
	   ```
6. Инициализация Go-модуля и зависимости
	1. go mod init backend
	2. go get github.com/lib/pq
	3. go get gopkg.in/yaml.v3
7. Сборка backend
	1. go build -o backend
	2. ls -l backend
8. Запуск backend вручную (тест)
	1. ./backend
	2. Ошибка pq: password authentication failed for user "postgres"
		1. Создать отдельного пользователя БД для backend
			1. sudo -u postgres psql
			2. CREATE USER backend_user WITH PASSWORD 'backend_pass';
			3. GRANT ALL PRIVILEGES ON DATABASE test TO backend_user;
			4. \c test
			5. GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO backend_user;
			6. \q
		2. Я использовал пользователя arskain с паролем 12345
	3. Ожидаемо в логах
		1. Backend API listening on 0.0.0.0:8080
9. Проверка через curl
	1. В другом терминале
		1. curl http://127.0.0.1:8080/user?id=5
		2. Ожидаемый ответ
			1. {"id":5,"name":"Charlie Davis","age":35}
		3. Проверка ошибки
			1. curl http://127.0.0.1:8080/user
## Шаг 10. systemd-сервисы
1. Backend как systemd-сервис Ubuntu
	1. Установка backend бинарника
		1. sudo cp ~/project/backend/backend /usr/local/bin/backend
		2. sudo chmod +x /usr/local/bin/backend
		3. Конфиг положим рядом
		4. sudo mkdir -p /etc/backend
		5. sudo cp ~/project/backend/config-backend.yaml /etc/backend/
	2. Unit-файл backend
		1. sudo nano /etc/systemd/system/backend.service
		2. ```
		   [Unit]
Description=Go Backend API
After=network.target postgresql.service

[Service]
ExecStart=/usr/local/bin/backend
WorkingDirectory=/etc/backend
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
		   ```
	3. Запуск backend
		1. sudo systemctl daemon-reload
		2. sudo systemctl enable backend
		3. sudo systemctl start backend
		4. sudo systemctl status backend
		5. Проверка
			1. curl http://127.0.0.1:8080/user?id=5
## Шаг 11. Сетевые ограничения (rules.sh) Ubuntu Backend
1. Файл rules.sh
	1. nano ~/project/rules.sh
	2. ```bash
	   #!/bin/bash

# Flush
ufw --force reset

# Default policies
ufw default deny incoming
ufw default allow outgoing

# Allow SSH
ufw allow 22/tcp

# Allow backend ONLY from proxy
ufw allow from 10.10.10.20 to any port 8080 proto tcp

# Enable firewall
ufw --force enable
	   ```
	3. Сделать исполняемым
		1. `chmod +x rules.sh`
	4. Применить
		1. `sudo ./project/rules.sh`
2. Проверка сетевой логики
	1. Backend снаружи — ЗАПРЕЩЁН
		1. curl http://<IP_VM>:8080/user?id=5
	2. Proxy — РАЗРЕШЁН
		1. curl http://<IP_VM>:5000/user?id=5

## Шаг 12. Финальные проверки 
1. Статус сервиса
`sudo systemctl status backend`
Должно быть:
- `active (running)`
- без ошибок

2. Проверка слушающего порта
`sudo ss -lntp | grep 8080`
Ожидаемо:
`LISTEN 0 0 0.0.0.0:8080`

3. Проверка доступа С ПРОКСИ (строго по ТЗ)
С **CentOS VM**:
`curl http://10.10.10.10:8080/user?id=1`
Ожидаемо:
`{"id":1,"name":"...","age":...}`

4. Статус Redis
`sudo systemctl status redis`

5. Статус proxy
`sudo systemctl status proxy`

6. Проверка proxy API
	`curl http://10.10.10.20:5000/user?id=1`
	Первый запрос:
	`{"cached":false,"user":{"id":1,"name":"...","age":...}}`
	 Второй запрос:
	`{"cached":true,"user":{"id":1,"name":"...","age":...}}`

## ШАГ 13. Пакетирование приложений
1. Backend API - Ubuntu
	1. ```bash
	mkdir -p backend-api_1.0/DEBIAN
	mkdir -p backend-api_1.0/opt/backend
	mkdir -p backend-api_1.0/etc/systemd/system
	   ```
	   2. ```bash
	sudo cp /usr/local/bin/backend ~/backend-api_1.0/opt/backend
	 sudo cp /etc/systemd/system/backend.service ~/backend-api_1.0/etc/systemd/system
	 sudo cp /opt/proxy/config-api.yaml ~/backend-api_1.0/opt/backend/
	 sudo chmod 755 ~/backend-api_1.0/opt/backend/backend
	      ```
	3. control-файл
		1. nano ~/backend-api_1.0/DEBIAN/control
		   ```ini
		   Package: backend-api
Version: 1.0
Section: base
Priority: optional
Architecture: amd64
Maintainer: arskain
Depends: postgresql
Description: Backend API service for user data
		   ```
	4. Сборка `.deb`
		1. `dpkg-deb --build backend-api_1.0`
2. Proxy API - Cent OS
	1. Стандартная RPM-структура
		1. ```bash
		   sudo mkdir -p ~/rpmbuild/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
		   sudo mkdir -p proxy-api
		   sudo cp /opt/proxy/cache-api.py ~/proxy-api
		   sudo cp /opt/proxy/config-api.yaml ~/proxy-api
		   sudo cp /etc/systemd/system/proxy.service ~/proxy-api/
		   sudo nano ~/proxy-api/requirements.txt
		   ```
	2. Архив с исходниками
		1. ```bash
		   tar czf proxy-api.tar.gz proxy-api
		   sudo mv proxy-api.tar.gz ~/rpmbuild/SOURCES/
		   ```
	3. nano ~/rpmbuild/SPECS/proxy-api.spec
		1. ```ini
		   Name: proxy-api
Version: 1.0
Release: 1%{?dist}
Summary: Flask proxy API with Redis cache
Source0: proxy-api.tar.gz

License: MIT
BuildArch: noarch
Requires: python3, redis

%description
Flask-based proxy API with Redis caching.

%prep
%setup -q -n proxy-api

%install
mkdir -p %{buildroot}/opt/proxy
cp -r * %{buildroot}/opt/proxy/

mkdir -p %{buildroot}/etc/systemd/system
if [ -f proxy.service ]; then
    cp proxy.service %{buildroot}/etc/systemd/system/
fi

%files
/opt/proxy
/etc/systemd/system/proxy.service

%post
systemctl daemon-reload
systemctl enable proxy
systemctl start proxy

%changelog
* Tue Jan 20 2026 Arskain
- Initial build
		   ```
	4. Сборка RPM
		1. `rpmbuild -ba ~/rpmbuild/SPECS/proxy-api.spec`
	5. Установка RPM
		1. `sudo dnf install ~/rpmbuild/RPMS/noarch/proxy-api-1.0-1.noarch.rpm`

