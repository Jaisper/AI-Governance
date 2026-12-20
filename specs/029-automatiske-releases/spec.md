# Spec 029 – Automatiske releases

## Baggrund
Specs/026 indførte versionsnumre, ændringslog og release notes. En release krævede, at nogen pushede et tag
`vX.Y.Z` til `main`. Det var bøvlet og blev ikke gjort: 0.25.0–0.28.0 har ingen tags. Uden tags kan man ikke slå
præcis den kode op, der var i drift ved en given version, og der er ingen release-side på GitHub.

## Krav
- **FR-1** Når en ny version når `main`, oprettes tag `vX.Y.Z` og GitHub-release automatisk. Ingen tagger manuelt.
- **FR-2** Tagget sidder på den commit, der første gang satte versionen i `pyproject.toml`. En version, der aldrig
  har stået i `pyproject.toml` (0.25.0), tagges på commitet lige før den næste versions bump.
- **FR-3** Versioner i `CHANGELOG.md` uden tag oprettes bagud, ældste først. Første gang gælder det 0.25.0–0.28.0.
- **FR-4** Release notes laves som i specs/026 ud fra forskellen til den forrige versions commit.
- **FR-5** Testene skal være grønne, før der tagges. Har alle versioner tag, gør jobbet ingenting.

## Uden for scope
Signerede tags og udgivelse af pakker.
