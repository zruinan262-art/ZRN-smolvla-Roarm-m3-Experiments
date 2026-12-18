from load import *
for i in range(360):
 if (O/'plan.json').exists():break
 time.sleep(1)
b,plan=load()
print("loaded",flush=True)
for i in range(480):
 if (O/'code/train.ready').exists():break
 time.sleep(1)
from train import run
run(b,plan)
