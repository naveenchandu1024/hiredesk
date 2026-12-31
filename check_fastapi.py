import os
sp = r'C:\Users\karri.chandu\AppData\Local\Programs\Python\Python312\Lib\site-packages'
files = os.listdir(sp)
fast_files = [f for f in files if 'fast' in f.lower()]
print("FastAPI related files:", fast_files)