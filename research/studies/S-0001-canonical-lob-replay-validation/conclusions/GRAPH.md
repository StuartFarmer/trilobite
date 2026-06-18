# Graph Notes

## Nodes

- `S-0001`: canonical LOB replay validation study.
- `P-0001`: independent LOB oracle validation posit.
- `P-0002`: Python/Cython backend parity posit.
- `P-0003`: L2 queue-assumption validation posit.
- `P-0004`: ledger sufficiency validation posit.
- `P-0005`: scope critique and canonicality conclusion posit.
- `R-0001@E-0001`: supported oracle validation result.
- `R-0001@E-0002`: supported backend parity result.
- `R-0001@E-0003`: supported L2 assumption result.
- `R-0001@E-0004`: supported ledger sufficiency result.
- `R-0001@E-0005`: supported synthesis result.
- `K-0001`: canonicality scope critique.
- `CL-0001`: bounded canonical replay conclusion.
- `C-0001`: proposed review-required claim.

## Edges

- `R-0001@E-0001` supports `P-0001`.
- `R-0001@E-0002` supports `P-0002`.
- `R-0001@E-0003` supports `P-0003`.
- `R-0001@E-0004` supports `P-0004`.
- `R-0001@E-0005` synthesizes `R-0001@E-0001`, `R-0001@E-0002`,
  `R-0001@E-0003`, and `R-0001@E-0004`.
- `K-0001` critiques `R-0001@E-0005`.
- `CL-0001` responds to `K-0001`.
- `CL-0001` proposes `C-0001`.
- `C-0001` requires human review before acceptance.
