long long conditional_sum(const int* data, unsigned long n, int threshold) {
    long long sum = 0;
    for (unsigned long i = 0; i < n; ++i) { if (data[i] >= threshold) sum += data[i]; }
    return sum;
}