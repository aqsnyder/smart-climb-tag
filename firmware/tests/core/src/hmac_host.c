/* Plain SHA-256 and HMAC for the tests. The firmware uses PSA crypto instead (src/crypto.c). */
#include <string.h>

#include "tag.h"

static const uint32_t K[64] = {
	0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98,
	0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
	0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8,
	0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
	0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819,
	0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
	0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
	0xc67178f2};

static uint32_t ror(uint32_t x, int n)
{
	return x >> n | x << (32 - n);
}

/* Messages here are short, so hash one flat buffer */
static void sha256(const uint8_t *msg, size_t len, uint8_t out[32])
{
	uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
	uint8_t buf[512] = {0};
	size_t total = (len + 9 + 63) / 64 * 64;

	memcpy(buf, msg, len);
	buf[len] = 0x80;
	for (int i = 0; i < 4; i++) {
		buf[total - 1 - i] = (uint32_t)(len * 8) >> (8 * i);
	}
	for (size_t b = 0; b < total; b += 64) {
		uint32_t w[64], v[8];

		for (int i = 0; i < 16; i++) {
			const uint8_t *p = buf + b + 4 * i;

			w[i] = (uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3];
		}
		for (int i = 16; i < 64; i++) {
			uint32_t a = w[i - 15], c = w[i - 2];

			w[i] = w[i - 16] + (ror(a, 7) ^ ror(a, 18) ^ a >> 3) + w[i - 7] +
			       (ror(c, 17) ^ ror(c, 19) ^ c >> 10);
		}
		memcpy(v, h, sizeof(v));
		for (int i = 0; i < 64; i++) {
			uint32_t t1 = v[7] + (ror(v[4], 6) ^ ror(v[4], 11) ^ ror(v[4], 25)) +
				      ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[i] + w[i];
			uint32_t t2 = (ror(v[0], 2) ^ ror(v[0], 13) ^ ror(v[0], 22)) +
				      ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));

			memmove(v + 1, v, 7 * sizeof(v[0]));
			v[4] += t1;
			v[0] = t1 + t2;
		}
		for (int i = 0; i < 8; i++) {
			h[i] += v[i];
		}
	}
	for (int i = 0; i < 32; i++) {
		out[i] = h[i / 4] >> (24 - 8 * (i % 4));
	}
}

int sct_hmac_sha256(const uint8_t key[SCT_KEY_LEN], const struct sct_buf *parts, size_t n, uint8_t out[32])
{
	uint8_t in[64 + 256], outer[64 + 32];
	size_t len = 64;

	memset(in, 0x36, 64);
	memset(outer, 0x5c, 64);
	for (int i = 0; i < SCT_KEY_LEN; i++) {
		in[i] ^= key[i];
		outer[i] ^= key[i];
	}
	for (size_t i = 0; i < n; i++) {
		if (len + parts[i].len > sizeof(in)) {
			return -1;
		}
		memcpy(in + len, parts[i].data, parts[i].len);
		len += parts[i].len;
	}
	sha256(in, len, outer + 64);
	sha256(outer, sizeof(outer), out);
	return 0;
}
