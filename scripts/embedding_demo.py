import numpy as np

# Synthetic feature vector for learning
embedding = np.arange(128, dtype=np.float32)

print("Embedding:", embedding)
print("Shape:", embedding.shape)
print("Dimensions:", embedding.ndim)
print("Number of values:", embedding.size)
print("Data type:", embedding.dtype)
print("Memory in bytes:", embedding.nbytes)