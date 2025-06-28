
import tkinter as tk
from tkinter import filedialog, messagebox
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256
import base64
import hashlib
import os
import qrcode
from PIL import ImageTk, Image

# RSA anahtarları üret
def generate_rsa_keys():
    key = RSA.generate(2048)
    private_key = key.export_key()
    public_key = key.publickey().export_key()
    with open("rsa_private.pem", "wb") as f:
        f.write(private_key)
    with open("rsa_public.pem", "wb") as f:
        f.write(public_key)

def encrypt_aes_key(aes_key, rsa_public_key):
    rsa_key = RSA.import_key(rsa_public_key)
    cipher_rsa = PKCS1_OAEP.new(rsa_key)
    encrypted_key = cipher_rsa.encrypt(aes_key)
    return base64.b64encode(encrypted_key).decode()

def decrypt_aes_key(encrypted_key_b64, rsa_private_key):
    rsa_key = RSA.import_key(rsa_private_key)
    cipher_rsa = PKCS1_OAEP.new(rsa_key)
    decrypted_key = cipher_rsa.decrypt(base64.b64decode(encrypted_key_b64))
    return decrypted_key

def sign_message(message, rsa_private_key):
    h = SHA256.new(message.encode())
    signer = pkcs1_15.new(RSA.import_key(rsa_private_key))
    return base64.b64encode(signer.sign(h)).decode()

def verify_signature(message, signature_b64, rsa_public_key):
    try:
        h = SHA256.new(message.encode())
        verifier = pkcs1_15.new(RSA.import_key(rsa_public_key))
        verifier.verify(h, base64.b64decode(signature_b64))
        return True
    except:
        return False

def pad(s):
    return s + (16 - len(s) % 16) * chr(16 - len(s) % 16)

def unpad(s):
    return s[:-ord(s[len(s)-1:])]

def encrypt():
    aes_key = hashlib.sha256(entry_key.get().encode()).digest()
    raw = pad(entry_plain.get())
    cipher = AES.new(aes_key, AES.MODE_ECB)
    encrypted = base64.b64encode(cipher.encrypt(raw.encode())).decode()
    with open("rsa_public.pem", "rb") as f:
        pubkey = f.read()
    enc_key = encrypt_aes_key(aes_key, pubkey)
    with open("rsa_private.pem", "rb") as f:
        privkey = f.read()
    signature = sign_message(entry_plain.get(), privkey)
    text_output.delete(1.0, tk.END)
    text_output.insert(tk.END, f"[AES Key (RSA):] {enc_key}\n[Mesaj:] {encrypted}\n[İmza:] {signature}")

def decrypt():
    try:
        encrypted_lines = entry_plain.get().split("\n")
        enc_key_b64 = encrypted_lines[0].replace("[AES Key (RSA):] ", "")
        encrypted_msg = encrypted_lines[1].replace("[Mesaj:] ", "")
        signature = encrypted_lines[2].replace("[İmza:] ", "")
        with open("rsa_private.pem", "rb") as f:
            privkey = f.read()
        aes_key = decrypt_aes_key(enc_key_b64, privkey)
        cipher = AES.new(aes_key, AES.MODE_ECB)
        decrypted = unpad(cipher.decrypt(base64.b64decode(encrypted_msg)).decode())
        with open("rsa_public.pem", "rb") as f:
            pubkey = f.read()
        verified = verify_signature(decrypted, signature, pubkey)
        text_output.delete(1.0, tk.END)
        text_output.insert(tk.END, decrypted + ("\n✅ İmza Doğrulandı" if verified else "\n❌ İmza Hatalı"))
    except Exception as e:
        messagebox.showerror("Hata", str(e))

def show_qr():
    with open("rsa_public.pem", "rb") as f:
        pubkey = f.read()
    qr = qrcode.make(pubkey.decode())
    qr_path = "rsa_pub_qr.png"
    qr.save(qr_path)
    qr_img = ImageTk.PhotoImage(Image.open(qr_path).resize((200, 200)))
    qr_label.config(image=qr_img)
    qr_label.image = qr_img

# Anahtar üretimi
if not os.path.exists("rsa_private.pem") or not os.path.exists("rsa_public.pem"):
    generate_rsa_keys()

# GUI
root = tk.Tk()
root.title("Kriptografi + Dijital İmza + QR Kod")
root.geometry("580x450")

tk.Label(root, text="Mesaj / Girdi (şifreli ya da açık):").pack()
entry_plain = tk.Entry(root, width=75)
entry_plain.pack(pady=5)

tk.Label(root, text="Parola (AES anahtarı için):").pack()
entry_key = tk.Entry(root, width=75, show="*")
entry_key.pack(pady=5)

tk.Button(root, text="🔐 Şifrele + İmzala", command=encrypt).pack(pady=5)
tk.Button(root, text="🔓 Deşifre + İmza Kontrolü", command=decrypt).pack(pady=5)

tk.Button(root, text="📷 QR Kod ile Public Key Göster", command=show_qr).pack(pady=5)

text_output = tk.Text(root, height=6, width=75)
text_output.pack()

qr_label = tk.Label(root)
qr_label.pack(pady=10)

root.mainloop()
"""aes key rsa: , mesaj ve imzayi doğrudan mesaj/girdi alanına yapıştırıp parolayı yazdıktan sonra çözebilirsin"""