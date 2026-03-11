# Secure File Encryption System (Cyber-Hacker Theme)

A military-grade AES-256 encryption based secure file storage system built with Python, Flask, PyCryptodome, and a responsive Cyberpunk-inspired frontend.

## Features
- **Hacker Aesthetic**: Dark mode, matrix green glow, tech-styled fonts.
- **AES-256 Encryption & Decryption**: Server-side cryptography using `PyCryptodome`.
- **User Authentication**: Secure Login/Registration with `bcrypt` password hashing.
- **SQLite Database**: Lightweight tracking of user records and file metadata.

## How to Run This Project Properly

**DO NOT** simply double-click the `index.html` file to try and open it. It is a Jinja2 template driven by Flask, and opening it directly will result in missing CSS and syntax errors. 

Please follow these exact steps:

### 1. Open Terminal in the Project Folder
Open your command prompt or Visual Studio Code terminal and ensure you are in the project's root folder:
`cd "f:/gfcct.in/Secure file encryption system using aes -256"`

### 2. Install Required Packages
```bash
pip install -r requirements.txt
```

### 3. Run the Flask Server
```bash
python app.py
```

### 4. Open in Browser
Once the server is running, you will see output like `* Running on http://127.0.0.1:5000`.
Open your favorite web browser (Chrome, Edge, Brave) and go to that exact address:
```
http://127.0.0.1:5000
```

## Kasa kaam karto ha project? (How it works under the hood)

1. **Jevha tu file upload kartos (Encryption):**
   - Tu ekhadi file select karun "Encrypt & Upload" var click kartos.
   - Backend la file aalyavar, server ek **random 32-byte key** (lock) ani **16-byte IV** (extra security) tayar karto.
   - Purna file `.bin` format madhe block-by-block encrypt hote **AES-256-CBC protocol** ne. 
   - Tumchi original file system madhun delete hote aur sirf vo ciphered `.bin` file `encrypted/` folder mein safe ghaltat.
   - Tya file la decrypt karnyasathi ji key lagte ti directly `database.db` madhe save hoti tya user chya naava khali.

2. **Jevha tu file download kartos (Decryption):**
   - Dashboard varun tu jevha "Decrypt & Download" click kartos.
   - Server tumchya database madhun ti secret AES key shodhto, ani encrypted file read karto.
   - Tya file thun IV baher kaun, tya key chya madata ne **reverse encryption algorithm** firewall run karto.
   - Decrypt zalyavar ti original file user la parat pathavli jaate (download hote). 

 (In Simple Terms): Tumchi file direct system la nahi disat. Tila ekdm garbled/scrambled text madhe thevla jaata, ani tyachi security chaavi fakth database password chya var thevli jaati!_
