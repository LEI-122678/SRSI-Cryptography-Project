# Resultados

| ID | Objetivo | Esperado | Observado | Estado | Evidência |
| --- | --- | --- | --- | --- | --- |
| tests.v2.test_v2_crypto::test_canonical_serialization | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_pss_signature_verifies | V2, unitário, funcional | Concluir sem falha | passed (0.051 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_pss_binding[signature] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_pss_binding[challenge] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_pss_binding[previous-session] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_pss_binding[envelope] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_pss_binding[role] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_oaep_master_round_trip | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_oaep[envelope] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_oaep[label] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_rfc5869_hkdf_vector | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_schedule_separates_each_direction_and_purpose | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_hmac_confirmation | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_hmac_confirmation[tag] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_hmac_confirmation[role] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_hmac_confirmation[transcript] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_negative_hmac_confirmation[key] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_known_aes128_gcm_empty_vector | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_crypto::test_authorization_is_idempotent_and_public_spki_is_required | V2, unitário, funcional | Concluir sem falha | passed (0.106 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_two_independent_sessions_in_three_processes | V2, integração, funcional | Concluir sem falha | passed (2.644 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_negative_unauthorized_registrations_and_v1_downgrade | V2, integração, negativo | Concluir sem falha | passed (0.808 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_negative_peer_process_closes_without_application[legacy] | V2, integração, negativo | Concluir sem falha | passed (0.420 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_negative_peer_process_closes_without_application[invalid-certificate] | V2, integração, negativo | Concluir sem falha | passed (0.620 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_negative_peer_process_closes_without_application[premature-application] | V2, integração, negativo | Concluir sem falha | passed (0.479 s) | PASS | pytest.txt |
| tests.v2.test_v2_integration::test_negative_peer_process_closes_without_application[wrong-confirmation] | V2, integração, negativo | Concluir sem falha | passed (0.555 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_gcm_both_directions[empty] | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_gcm_both_directions[short] | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_gcm_both_directions[utf8] | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_gcm_both_directions[maximum] | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_nonce_construction_and_bound | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[ciphertext] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[tag] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[aad] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[sequence] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[session] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_record_does_not_advance_counter[direction] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_aad_is_canonical_and_contains_context | V2, unitário, funcional | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_repeated_record | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_tampered_close_and_genuine_acknowledgement | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_counter_limit_reserves_close_and_prevents_overflow | V2, unitário, funcional | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_unexpected_state_on_wire | V2, unitário, negativo | Concluir sem falha | passed (0.002 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_noninteger_sequence[True] | V2, unitário, negativo | Concluir sem falha | passed (0.001 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_noninteger_sequence[0] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
| tests.v2.test_v2_records::test_negative_noninteger_sequence[1.0] | V2, unitário, negativo | Concluir sem falha | passed (0.000 s) | PASS | pytest.txt |
