# Backend documentation

Start with the [project README](../README.md) for features and first-run commands.

| Purpose | Guide |
| --- | --- |
| Layers, ownership and design decisions | [Architecture](architecture.md) |
| Setup, configuration and contribution | [Development](development.md) |
| Local Docker and hosted operation | [Deployment](deployment.md) |
| Test commands, isolation and evidence limits | [Testing](testing.md) |
| Remaining implementation and validation | [TODO](TODO.md) |
| Schema, relationships, migrations and imports | [Database](database.md) |
| HTTP contracts and prediction/evaluation semantics | [API](api.md) |

The single [Gold Team guide](development.md#gold-team-implementation-guide) documents authentication implementation and acceptance; approved policies are recorded in [API contracts](api.md#authentication-and-saved-record-access). [Source provenance](../data/README.md), [verification evidence](../data/verification/README.md), and versioned evaluation/research packages remain beside their data. Checksum-pinned package documentation is historical evidence and must not be rewritten for navigation cleanup.

Cross-repository links target the final `master` documentation paths and require publication of both repositories. Local files alone do not establish remote availability.

Current guest/authenticated boundaries: [approved access policy and manual verification](access-policy.md).
