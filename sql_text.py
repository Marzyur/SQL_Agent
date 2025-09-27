import pandas as pd
from dotenv import load_dotenv
from tabulate import tabulate
import os
import re
from dotenv import load_dotenv
from groq import Groq
import pandas as pd
import sqlite3

load_dotenv()
client=Groq(api_key=os.getenv("GROQ_API_KEY"))

def generate_schema_from_df(df):
    return "\n".join([f"- {col}:{str(dtype).upper()}" for col,dtype in zip(df.columns,df.dtypes)])

def generate_sample_data_markdown(df,row=3):
    return tabulate(df.head(row),headers='keys',tablefmt='github',showindex=False)

def generate_sql_from_question(question,df,table_name="data"):
    schema=generate_schema_from_df(df)
    sample_data=generate_sample_data_markdown(df)
    prompt=f"""
            You are a senior SQL developer.
            You are working with a SQLite database containing one table name '{table_name}'.
            You are provided question : {question}
            Schema:{schema}
            sample data:{sample_data}
            Format:
            ```sql
            SELECT ...
            ```
        """
    response=client.chat.completions.create(
     model="meta-llama/llama-4-scout-17b-16e-instruct",
     messages=  [{"role":"user","content":prompt}] 
    )
    content=response.choices[0].message.content.strip()
    match=re.search(r"```sql\n(.*?)```",content,re.DOTALL)
    return match.group(1).strip() if match else content

def load_csv_to_sqlite(csv_path,table_name="data"):
    df=pd.read_csv(csv_path)
    conn=sqlite3.connect(":memory:")
    df.to_sql(table_name,conn,index=False,if_exists="replace")
    return conn,df

def execute_sql(conn,sql_query):
    try:
        df_result=pd.read_sql_query(sql_query,conn)
        return df_result
    except Exception as e:
        return {"error":str(e)}
    
def process_query(csv_path,question):
    print(f"[Info] Loading CSV from: {csv_path}")
    conn,df=load_csv_to_sqlite(csv_path)

    print(f"[Info] Generating SQL for:'{question}'")
    sql=generate_sql_from_question(question,df)

    print(f"[DEBUG] Generating SQL:{sql}")
    result=execute_sql(conn,sql)

    print("[RESULT]")
    print(result if isinstance(result,str) else result.to_markdown(index=False))

if __name__=="__main__":
    csv_path=input("Enter CSV file path:").strip()
    question=input("Enter your question:").strip()

    process_query(csv_path,question)

