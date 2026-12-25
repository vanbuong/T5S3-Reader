#pragma once

#include <esp_idf_version.h>

#include <cstddef>
#include <cstdint>
#include <cstring>

#if ESP_IDF_VERSION_MAJOR >= 6
#include <psa/crypto.h>  // mbedTLS 4 offers SHA-256 only through PSA Crypto
#else
#include <mbedtls/sha256.h>
#endif

// Incremental SHA-256. If the crypto driver fails, finish() returns all zeros, so a comparison fails closed.
class Sha256 {
 public:
  static constexpr size_t DIGEST_SIZE = 32;

#if ESP_IDF_VERSION_MAJOR >= 6
  Sha256() : ok(psa_crypto_init() == PSA_SUCCESS && psa_hash_setup(&op, PSA_ALG_SHA_256) == PSA_SUCCESS) {}
  ~Sha256() { psa_hash_abort(&op); }

  void update(const uint8_t* data, size_t length) { ok = ok && psa_hash_update(&op, data, length) == PSA_SUCCESS; }

  void finish(uint8_t* digest) {
    size_t written = 0;
    if (!ok || psa_hash_finish(&op, digest, DIGEST_SIZE, &written) != PSA_SUCCESS || written != DIGEST_SIZE) {
      memset(digest, 0, DIGEST_SIZE);
    }
  }
#else
  Sha256() {
    mbedtls_sha256_init(&ctx);
    mbedtls_sha256_starts(&ctx, /*is224=*/0);
  }
  ~Sha256() { mbedtls_sha256_free(&ctx); }

  void update(const uint8_t* data, size_t length) { mbedtls_sha256_update(&ctx, data, length); }
  void finish(uint8_t* digest) { mbedtls_sha256_finish(&ctx, digest); }
#endif

  Sha256(const Sha256&) = delete;
  Sha256& operator=(const Sha256&) = delete;

 private:
#if ESP_IDF_VERSION_MAJOR >= 6
  psa_hash_operation_t op = PSA_HASH_OPERATION_INIT;
  bool ok;
#else
  mbedtls_sha256_context ctx;
#endif
};
