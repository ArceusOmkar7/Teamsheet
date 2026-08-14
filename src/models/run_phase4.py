import time
from src.models.evaluate import run_full_evaluation

def main():
    start = time.time()
    print("=================================================================")
    print("       STARTING PHASE 4: BASELINES & ML BENCHMARKING PIPELINE    ")
    print("=================================================================")
    
    results = run_full_evaluation()
    
    elapsed = round(time.time() - start, 2)
    print("\n=================================================================")
    print(f"       PHASE 4 COMPLETE IN {elapsed} SECONDS!                     ")
    print("=================================================================")

if __name__ == "__main__":
    main()
