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
