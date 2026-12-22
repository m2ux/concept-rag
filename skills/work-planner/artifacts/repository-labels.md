# Repository Labels

The labels available for issue metadata in one repository.

## Operations

### Ensure Repository Labels

The required label definitions available for issue publication.

#### 1. Read Repository Labels

List Labels for [Repository](#repository).

List the labels that exist in the repository and provide [Label Identity](#label-identity) to the requester.

Run in the repository checkout.

`gh api "repos/[<owner>](#repository)/[<repo>](#repository)/labels?per_page=100" --jq '.[].name'`

#### 2. Compare Required Names

Compare the provided labels with the required definitions in [Label Identity](#label-identity).

#### 3. Create Missing Labels

Create Label for each absent required definition.

Create the label with its specified name, colour and description, and provide [Label Identity](#label-identity) to the requester.

Run in the repository checkout.

Command values follow [owner](#repository).

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/labels -f name='[<label>](#label-identity)' -f color=[<hex-colour>](#label-identity) -f description='[<description>](#label-identity)' --jq .name`

#### 4. Provide Available Labels

Provide the available [Label Identity](#label-identity); an unknown definition is a finding to resolve before publication.

## Fields

### Label Identity

Each label has a name, colour and description. Issue assignments use labels that exist in the repository.

A required definition is a label name its caller supplies that opens with `type:`, `theme:` or `priority:`, with the colour and description this field gives it. A supplied name of any other form, such as `tech-debt`, that the repository lacks is an unknown definition: this field gives it no description, and it is not created.

- **Colour.**
  `ededed`, a neutral grey, for every label this operation creates. The skill reads a label by its name alone, so a project recolours one freely.
- **Description.**
  What the label marks, as the field defining it states: what [Registration](work-kind.md#registration) says its kind is for a `type:*` label, the text of the Description its row holds in the project's [Themes](../configuration.md#themes) for a `theme:*` label, and the rank [Priority Label](work-priority.md#priority-label) gives its number for a priority label.

### Repository

The supplied repository owner and name.
