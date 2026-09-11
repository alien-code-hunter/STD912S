"""
Cross-check the from-scratch results against a real library.

This is NOT what you submit as "the implementation" -- the assignment
wants your own Apriori/FP-Growth code (apriori.py, fpgrowth.py). Use
this only to prove your from-scratch results are correct.

Run in Colab: first cell -> !pip install mlxtend
"""

import pandas as pd
from mlxtend.frequent_patterns import apriori, fpgrowth
from mlxtend.preprocessing import TransactionEncoder

transactions = [
    ["Bread", "Milk"],
    ["Bread", "Diaper", "Beer", "Eggs"],
    ["Milk", "Diaper", "Beer", "Cola"],
    ["Bread", "Milk", "Diaper", "Beer"],
    ["Bread", "Milk", "Diaper", "Cola"],
]

# mlxtend wants a one-hot-encoded DataFrame, not raw transaction lists.
te = TransactionEncoder()
te_array = te.fit(transactions).transform(transactions)
df = pd.DataFrame(te_array, columns=te.columns_)

# mlxtend's min_support is a FRACTION, not a count -- the assignment
# gives a count of 2 out of 5 transactions, so min_support = 2/5 = 0.4.
min_support_count = 2
min_support_fraction = min_support_count / len(transactions)

print("Apriori (mlxtend):")
print(apriori(df, min_support=min_support_fraction, use_colnames=True))

print("\nFP-Growth (mlxtend):")
print(fpgrowth(df, min_support=min_support_fraction, use_colnames=True))
