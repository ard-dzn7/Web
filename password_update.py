import mysql.connector
from werkzeug.security import generate_password_hash

conn = mysql.connector.connect(
    host='localhost',
    user='root',          
    password='1234', 
    database='product_table' 
)
cursor = conn.cursor(dictionary=True)

cursor.execute("SELECT * FROM kullaniciBilgisi")
kullanicilar = cursor.fetchall()

for kullanici in kullanicilar:
    mevcut_sifre = kullanici['password']
    
    if not mevcut_sifre.startswith('scrypt:') and not mevcut_sifre.startswith('pbkdf2:'):
        yeni_hash = generate_password_hash(mevcut_sifre)
        
        cursor.execute(
            "UPDATE kullaniciBilgisi SET password = %s WHERE username = %s", 
            (yeni_hash, kullanici['username'])
        )
        print(f"{kullanici['username']} kullanıcısının şifresi güvenli hale getirildi!")

conn.commit()
cursor.close()
conn.close()
print("Tüm şifreler dönüştürüldü.")