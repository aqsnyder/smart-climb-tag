#include <psa/crypto.h>

#include <errno.h>

#include "hw.h"

int crypto_init(void)
{
	return psa_crypto_init() == PSA_SUCCESS ? 0 : -EIO;
}

int crypto_random(void *buf, size_t len)
{
	return psa_generate_random(buf, len) == PSA_SUCCESS ? 0 : -EIO;
}

int sct_hmac_sha256(const uint8_t key[SCT_KEY_LEN], const struct sct_buf *parts, size_t n, uint8_t out[32])
{
	psa_key_attributes_t attr = PSA_KEY_ATTRIBUTES_INIT;
	psa_mac_operation_t op = PSA_MAC_OPERATION_INIT;
	psa_key_id_t id = 0;
	psa_status_t st;
	size_t len = 0;

	psa_set_key_usage_flags(&attr, PSA_KEY_USAGE_SIGN_MESSAGE);
	psa_set_key_algorithm(&attr, PSA_ALG_HMAC(PSA_ALG_SHA_256));
	psa_set_key_type(&attr, PSA_KEY_TYPE_HMAC);
	psa_set_key_bits(&attr, SCT_KEY_LEN * 8);
	st = psa_import_key(&attr, key, SCT_KEY_LEN, &id);
	if (st != PSA_SUCCESS) {
		return -EIO;
	}
	st = psa_mac_sign_setup(&op, id, PSA_ALG_HMAC(PSA_ALG_SHA_256));
	for (size_t i = 0; i < n && st == PSA_SUCCESS; i++) {
		st = psa_mac_update(&op, parts[i].data, parts[i].len);
	}
	if (st == PSA_SUCCESS) {
		st = psa_mac_sign_finish(&op, out, 32, &len);
	}
	if (st != PSA_SUCCESS) {
		psa_mac_abort(&op);
	}
	psa_destroy_key(id);
	return st == PSA_SUCCESS && len == 32 ? 0 : -EIO;
}
