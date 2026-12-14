"""
02_run_taaco.py
Run TAACO 2.1.3 (official Python 3 source: https://github.com/LCR-ADS-Lab/TAACO, commit ae5340c)
on a folder of .txt files, without the GUI.

Usage (run with the TAACO folder as the working directory, because TAACO opens its
resource files by relative path):
    cd /path/to/TAACO
    python /path/to/02_run_taaco.py <input_folder> <output_csv>

Requirements: Python 3, spaCy 3.x and the en_core_web_sm model, numpy.
All indices are computed except source-text overlap (not applicable: no source text) and the
tagged-text dump. Which indices enter the main models is set in the concept note (Table 2), not here.
"""
import sys, os, time

indir, outcsv = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.getcwd())
from TAACOnoGUI import runTAACO

options = {
    "sourceKeyOverlap": False, "sourceLSA": False, "sourceLDA": False, "sourceWord2vec": False,
    "wordsAll": True, "wordsContent": True, "wordsFunction": True, "wordsNoun": True,
    "wordsPronoun": True, "wordsArgument": True, "wordsVerb": True, "wordsAdjective": True,
    "wordsAdverb": True, "overlapSentence": True, "overlapParagraph": True,
    "overlapAdjacent": True, "overlapAdjacent2": True, "otherTTR": True,
    "otherConnectives": True, "otherGivenness": True, "overlapLSA": True, "overlapLDA": True,
    "overlapWord2vec": True, "overlapSynonym": True, "overlapNgrams": True,
    "outputTagged": False, "outputDiagnostic": True,
}
t0 = time.time()
n = len([f for f in os.listdir(indir) if f.endswith(".txt")])
print(f"TAACO 2.1.3 on {n} files from {indir}", flush=True)
runTAACO(indir, outcsv, options)
print(f"done in {time.time() - t0:.0f} s -> {outcsv}", flush=True)
