## Summary

<!-- Briefly describe what this PR adds or fixes. -->

## Verification Checklist

- [ ] `python3 scripts/sync_skills.py --check` passes with zero mirror drift
- [ ] `python3 scripts/validate_svg.py --all` passes for all canonical and mirrored example SVGs
- [ ] `python3 -m unittest discover -s tests -v` passes all unit tests
- [ ] `git diff --check` reports zero trailing whitespace or conflict markers
- [ ] For changes to card delivery, generate a card and open the downloaded PNG in a phone gallery.
