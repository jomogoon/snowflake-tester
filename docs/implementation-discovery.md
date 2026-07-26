# Implementation Discovery

> Status: `NOT_STARTED`
>
> Canonical language: English. See the
> [Korean reference](ko/implementation-discovery.md).
>
> Update this document during Phase 0 of
> `docs/03-implementation-plan.md` while investigating the actual corporate
> repository. Do not interpret `TBD` as a confirmed fact.

## 1. Discovery Information

- Discovery date/time: TBD
- Investigator: TBD
- Target branch/commit: TBD
- In scope: TBD
- Out of scope: TBD

## 2. Repository Inventory

### DDL Locations and Types

TBD

### Existing Templates and Dependency Representation

TBD

### Build, Lint, and Test Tools

TBD

### Supporting File Evidence

TBD

## 3. Current DDL Release Flow

```text
TBD
```

### Execution Commands

TBD

### Approval and Deployment Owners

TBD

## 4. CI Environment

- CI platform: TBD
- Execution runtime: TBD
- Package manager: TBD
- Artifact mechanism: TBD
- Workload identity/authentication: TBD
- Network constraints: TBD

## 5. Snowflake Environment

### Account and Environment Relationship

TBD

### SOR Delivery Method

TBD

### Allowed UAT Create/Drop Scope

TBD

### Allowed PROD Read-Only Test Scope

TBD

### Query and Cost Metadata Access

TBD

### VS Code and Snowflake Connection TODO

- Approved VS Code extension or client: TBD
- Approved authentication method: TBD
- Account/Role/Warehouse context-selection procedure: TBD
- Safe read-only connection-verification procedure: TBD
- Procedure that confirms PROD mutation is not possible: TBD
- Approved bounded source-inspection query templates: TBD
- Exploration row/scan/time limits: TBD
- Query ID and evidence-capture procedure: TBD

### Sample Row and De-identification Policy TODO

- Whether developers may inspect live sample rows: TBD
- Whether any sampled value may become a committed fixture: TBD
- Sensitive-data classification and prohibited fields: TBD
- Required masking, tokenization, or synthetic replacement: TBD
- Required Data Owner/Security/Privacy approval: TBD
- Local/exported-data retention and deletion rules: TBD
- Approved evidence format that excludes unrestricted raw rows: TBD

## 6. Terraform Interface Facts

- Terraform repository/module: TBD
- Role/Grant management model: TBD
- Warehouse management model: TBD
- Change-request owner/process: TBD
- Candidate minimum changes: TBD

## 7. Pilot Candidates

### Candidate Object

TBD

### Selection Rationale

TBD

### Source Dependencies

TBD

### Output Contract and Business Grain

TBD

### Historical Defect to Reproduce

TBD

### Business/Data Owner

TBD

## 8. Confirmed Assumptions

| ID | Confirmed fact | Evidence |
|---|---|---|
| TBD | TBD | File, command, or owner |

## 9. Open Questions

| ID | Question | Required decision | Owner | Blocked Phase |
|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD |

## 10. Phase 1 Proposed Changes

### Files to Change

TBD

### Approved Runtime and Dependencies

TBD

### Unit Tests and Validation Commands

TBD

### Excluded Scope

TBD

## 11. Risks and Blockers

| Risk/Blocker | Impact | Response or required decision |
|---|---|---|
| TBD | TBD | TBD |

## 12. Phase 0 Exit Criteria

- [ ] Pilot DDL reproduction command confirmed
- [ ] Pilot sources and output contract identified
- [ ] UAT CI namespace agreed
- [ ] PROD-read and UAT-mutation permission boundaries agreed
- [ ] Runtime and dependency policy confirmed
- [ ] Historical defect can be represented as a fixture
- [ ] Sample-row and fixture-data handling policy confirmed
- [ ] Terraform interface and owner confirmed
- [ ] Phase 1 file and test plan approved

## 13. Approval

- Technical owner: TBD
- DDL release owner: TBD
- Terraform owner: TBD
- Data/Business owner: TBD
- Security/Privacy reviewer, if required: TBD
- Approval date: TBD
