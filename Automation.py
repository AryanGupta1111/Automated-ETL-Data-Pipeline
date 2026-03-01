import pandas as pd
import glob
import mysql.connector
import re

# 1️⃣ MERGE ALL CSV FILES
files = glob.glob("*.csv")  # all CSVs in folder
df_list = []
for file in files:
    df = pd.read_csv(file)
    df_list.append(df)

df = pd.concat(df_list, ignore_index=True)
print("Files merged")

# 2️⃣ CLEAN DATA

# Clean column names
df.columns = df.columns.str.strip().str.lower()

# Remove duplicate reviews
df.drop_duplicates(subset='review_id', inplace=True)

# Fill missing numeric values
df['rating'] = df['rating'].fillna(0)
df['discount_percentage'] = df['discount_percentage'].fillna(0)
df['discounted_price'] = df['discounted_price'].fillna("₹0")
df['actual_price'] = df['actual_price'].fillna("₹0")
df['rating_count'] = df['rating_count'].fillna(0)

# Clean rating_count (remove commas)
df['rating_count'] = df['rating_count'].astype(str).str.replace(',', '')
df['rating_count'] = pd.to_numeric(df['rating_count'], errors='coerce').fillna(0).astype(int)

# Convert prices from "₹1,299" → 1299
def clean_price(x):
    if pd.isna(x):
        return 0
    return float(re.sub(r'[^\d.]', '', str(x)))

df['discounted_price'] = df['discounted_price'].apply(clean_price)
df['actual_price'] = df['actual_price'].apply(clean_price)

print("Data cleaned")

# 3️⃣ CONNECT TO MYSQL
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="7289",  # change this
    database="database1"  # change this
)
cursor = conn.cursor()

text_columns = ['product_id','product_name','category','about_product',
                'user_id','user_name','review_id','review_title',
                'review_content','img_link','product_link']
for col in text_columns:
    df[col] = df[col].fillna('')

# 4️⃣ INSERT INTO MYSQL
for _, row in df.iterrows():
    cursor.execute("""
    INSERT INTO table2 (
        product_id, product_name, category, discounted_price, actual_price,
        discount_percentage, rating, rating_count, about_product, user_id,
        user_name, review_id, review_title, review_content, img_link, product_link
    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
""", (
    row['product_id'], row['product_name'], row['category'],
    row['discounted_price'], row['actual_price'],
    row['discount_percentage'], row['rating'],
    row['rating_count'], row['about_product'],
    row['user_id'], row['user_name'],
    row['review_id'], row['review_title'],
    row['review_content'], row['img_link'],
    row['product_link']
))

conn.commit()
print("Inserted into MySQL")

# 5️⃣ CREATE SUMMARY FOR TABLEAU
summary = pd.read_sql("""
    SELECT category, COUNT(review_id) AS total_reviews, AVG(rating) AS avg_rating
    FROM table2
    GROUP BY category
""", conn)

summary.to_csv("dashboard.csv", index=False)
print("Dashboard summary created")

conn.close()