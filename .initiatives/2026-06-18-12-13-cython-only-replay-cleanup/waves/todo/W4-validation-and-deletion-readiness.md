# W4: Validation And Deletion Readiness

**Status**: TODO
**Entry**:
All product surfaces have been migrated to typed Cython.
**Exit**:
The repo passes clean build, test, coverage, notebook, and guardrail checks.
**Parallelization**:
Sequential (1 owner): S4.1 clean rebuild first, S4.2 full validation second,
S4.3 guardrail audit last.
**Deliverables**:
D5, D6

## Tickets
- S4.1-clean-cython-rebuild.md
- S4.2-full-test-and-coverage-validation.md
- S4.3-deletion-readiness-audit.md

## Exit Criteria
- [ ] Cython extension rebuild succeeds from clean source.
- [ ] Full pytest and coverage gates pass.
- [ ] Guardrail scan has no product-path references to removed surfaces.
