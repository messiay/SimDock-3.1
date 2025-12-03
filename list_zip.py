import zipfile

zip_path = "bin/qvina_repo.zip"

with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    found = False
    for file in zip_ref.namelist():
        if file.endswith(".exe"):
            print(file)
            found = True
    if not found:
        print("No .exe files found in zip.")
