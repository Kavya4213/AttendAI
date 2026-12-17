import numpy as np


def cosine_similarity(a, b):

    dot_product = np.dot(a, b)

    magnitude_a = np.linalg.norm(a)
    magnitude_b = np.linalg.norm(b)

    if magnitude_a == 0 or magnitude_b == 0:
        raise ValueError("Zero vector has no direction")

    return dot_product / (magnitude_a * magnitude_b)


def euclidean_distance(a, b):

    return np.linalg.norm(a - b)


def main():

    a = np.array([4, 3])
    b = np.array([1.5, 4.5])

    print("Dot product:", np.dot(a, b))

    print("Cosine similarity:",
          cosine_similarity(a, b))

    print("Euclidean distance:",
          euclidean_distance(a, b))


if __name__ == "__main__":
    main()