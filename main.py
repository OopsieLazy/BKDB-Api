import uvicorn
from fastapi import FastAPI
app = FastAPI()

class Database:
    def __init__(self):
        self.data = 0

    def create_table(self):
        pass

    def insert_data(self):
        pass

    def delete_data(self):
        pass

    def fetch_data(self):
        pass



@app.get("/")
async def root():
    return {"message": "Hello World"}

if __name__ == "__main__":
    backend = Database()
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

# or use "python -m uvicorn main:app --reload" to run the server locally #