{
  description = "Conventions, tools, and a starter seed for Markdown work-memory workspaces";

  # .patterns/knowledge-base-kit is a git submodule (tuteur, the input still named graft)
  inputs.self.submodules = true;
  inputs = {
    graft.url = "github:danielnaab/tuteur/v0.6.1";
    nixpkgs.follows = "graft/nixpkgs";
    # pot (since v3.2.1): with it, mkFlake builds packages.<system>.pot-kits, so the kit's own commands are this repo's kit
    # and CI runs them with pot (.github/workflows/pot.yml); pot-action's ci root takes the same pot
    pot.url = "github:danielnaab/pot/v0.15.1";
  };

  outputs = { self, graft, ... }@inputs:
    graft.lib.mkFlake {
      inherit inputs;
      # The kit's tools, apps and packages come from pattern.nix, exactly as a workspace that pins the kit gets
      # them, so they are defined once. The kit has no notebook-kit.yaml (no task records), so no task check.
      perSystem = { pkgs, lib, system, patterns, ... }:
        let
          kit = consumer: import ./pattern.nix { inherit pkgs lib system patterns consumer; pattern = self; };
          own = kit self;
          python = pkgs.python3.withPackages (ps: [ ps.pyyaml ]);
          # the seed: a workspace's source, with its notebook-kit.yaml, empty task index and empty tasks.facts.json
          seeded = kit ./seed/common;
          names = [ "check-kb" "check-obsidian" "check-tasks" "check-templates" "just" "markdownlint-cli2"
                    "nb-convert" "nb-fix-links" "nb-index" "nb-move" "nb-names" "nb-pre-commit" "nb-queue" "upgrade-obsidian" ];
        in
        {
          inherit (own) tools apps packages;
          # the repo kit: the kit's own commands, as pot runs them in this repository (none requests anything)
          inherit (own) kit;
          checks = own.checks // {
            # the repo kit's bundle (inputs.pot): what pot-action's export takes, built so a kit pot refuses fails here
            pot-kits = self.packages.${system}.pot-kits;
            tests = pkgs.runCommand "kit-tests" {
              nativeBuildInputs = [ python pkgs.git pkgs.just pkgs.markdownlint-cli2 ];
              KBI_SRC = "${patterns.knowledge-base-kit}/src";
              PYTHONDONTWRITEBYTECODE = "1";
            } ''
              cp -r ${self} src && chmod -R u+w src && cd src
              python -m unittest discover -s tests -v
              touch $out
            '';
            # pattern.nix's contract: the tools, an app per kit tool, and the task check only for a workspace with a
            # notebook-kit.yaml (it passes on the seed)
            pattern-nix =
              assert lib.assertMsg (lib.attrNames own.tools == names) "pattern.nix: tools are ${toString (lib.attrNames own.tools)}";
              assert lib.assertMsg (lib.attrNames own.apps == lib.subtractLists [ "just" "markdownlint-cli2" "nb-pre-commit" ] names)
                "pattern.nix: apps are ${toString (lib.attrNames own.apps)}";
              assert lib.assertMsg (own.checks == { }) "pattern.nix: no notebook-kit.yaml, no task check";
              # kit 1.3 (pot 0.15.0): a command per tool of the kit's own, and the pre-commit hook command;
              # none requests anything, so a workspace grants nothing for them
              assert lib.assertMsg (own.kit.version == "1.3") "pattern.nix: kit 1.3";
              # check-kb is the kit's one gate: its dispatched run leaves a check/1 note
              assert lib.assertMsg (lib.attrNames (lib.filterAttrs (_: r: r ? produces) own.kit.recipes) == [ "check-kb" ]
                && own.kit.recipes.check-kb.produces == "check/1") "pattern.nix: check-kb produces check/1, and only it";
              assert lib.assertMsg (lib.attrNames own.kit.commands == lib.subtractLists [ "just" "markdownlint-cli2" ] names)
                "pattern.nix: commands are ${toString (lib.attrNames own.kit.commands)}";
              assert lib.assertMsg (lib.all (c: !(c ? requests)) (lib.attrValues own.kit.commands)) "pattern.nix: a command requests nothing";
              assert lib.assertMsg (own.kit.commands.nb-pre-commit.hook == "pre-commit") "pattern.nix: the pre-commit hook command";
              assert lib.assertMsg (lib.all (r: lib.elem (lib.head (lib.splitString " " r.run)) (lib.attrNames own.kit.commands))
                (lib.attrValues own.kit.recipes)) "pattern.nix: each recipe runs one of the kit's commands";
              assert lib.assertMsg (lib.attrNames seeded.checks == [ "tasks" ]) "pattern.nix: the seed gets the task check";
              pkgs.runCommand "pattern-nix-test" { nativeBuildInputs = lib.attrValues own.tools ++ [ pkgs.git ]; } ''
                test -e ${seeded.checks.tasks}
                test -e ${own.packages.obsidian-plugins}
                mkdir ws && cd ws
                printf 'tasks: false\n' > notebook-kit.yaml
                check-tasks --root . | grep -q 'skipped'
                # the wrapped commands pass their flags through: --findings prints nothing when skipped
                test -z "$(check-tasks --root . --findings)"
                mkdir -p notebook/wiki && printf '[[A b]]\n' > notebook/wiki/x.md
                nb-fix-links --root . notebook/wiki/x.md | grep -qF -- '-> [A b](A%20b.md)'
                # tasks: false, so the queue has nothing to read and says so without failing
                nb-queue --root .
                grep -qxF '[A b](A%20b.md)' notebook/wiki/x.md
                # the hook command: nothing staged, nothing to check
                git init -q . && nb-pre-commit
                # every staged name is one argument: a heading without its blank line fails, whatever the name
                printf '# A\n\ntext\n' > plain.md
                printf '# A\ntext\n' > 'a — b.md' && printf '# A\ntext\n' > '#a c.md'
                git add plain.md 'a — b.md' '#a c.md'
                if nb-pre-commit > lint.out 2>&1; then echo 'nb-pre-commit passed bad Markdown' >&2; exit 1; fi
                grep -q 'Linting: 3 file(s)' lint.out && grep -q '^a — b.md:1 MD022' lint.out && grep -q '^#a c.md:1 MD022' lint.out
                touch $out
              '';
          };
        };
    };
}
