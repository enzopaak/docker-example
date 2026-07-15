import os
from typing import List, Dict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg2

app = FastAPI()

# 1. OUR DATA MODEL (What a User looks like)
class User(BaseModel):
    name: str
    email: str

# 2. THE BLUEPRINT (Our Repository Interface)
class UserRepository:
    def save(self, user: User) -> None:
        raise NotImplementedError
    
    def get_all(self) -> List[Dict]:
        raise NotImplementedError

# -------------------------------------------------------------
# OPTION A: THE IN-MEMORY REPOSITORY (Data disappears on restart)
# -------------------------------------------------------------
class InMemoryUserRepository(UserRepository):
    def __init__(self):
        self.users = []

    def save(self, user: User):
        self.users.append({"name": user.name, "email": user.email})

    def get_all(self):
        return self.users

# -------------------------------------------------------------
# OPTION B: THE POSTGRES REPOSITORY (Data is saved safely)
# -------------------------------------------------------------
class PostgresUserRepository(UserRepository):
    def __init__(self, db_url: str):
        self.db_url = db_url

    def save(self, user: User):
        conn = psycopg2.connect(self.db_url)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (name, email) VALUES (%s, %s);", 
            (user.name, user.email)
        )
        conn.commit()
        cur.close()
        conn.close()

    def get_all(self):
        conn = psycopg2.connect(self.db_url)
        cur = conn.cursor()
        cur.execute("SELECT name, email FROM users;")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [{"name": r[0], "email": r[1]} for r in rows]


# -------------------------------------------------------------
# THE SWAP ZONE (This is what the assignment means)
# -------------------------------------------------------------
# repo = InMemoryUserRepository()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:supersecretpassword@localhost:5432/myapp")
repo = PostgresUserRepository(DATABASE_URL)

@app.post("/users")
def create_user(user: User):
    try:
        repo.save(user)
        return {"message": "User created successfully!"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/users")
def get_users():
    return repo.get_all()