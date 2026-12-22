#!/usr/bin/env bash
# Exercise the real auditor on tiny, isolated packages. No Mathlib build needed.
set -eu
cd "$(dirname "$0")"
lean_bin=$(elan which lean)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp Audit.lean "$scratch/"
cd "$scratch"
export LEAN_PATH=.
mkdir ResearchLab Studies
echo 'theorem sample : True := True.intro' > ResearchLab.lean
echo 'import ResearchLab' > Studies.lean
echo 'theorem application : True := sample' >> Studies.lean

compile() {
    "$lean_bin" -o "$1.olean" "$1.lean"
}
reject() {
    if "$lean_bin" Audit.lean >output 2>&1 || ! grep -Fq "$1" output; then
        cat output
        echo "Did not detect $1" >&2
        exit 1
    fi
}
compile ResearchLab
compile Studies
"$lean_bin" Audit.lean >output || { cat output; exit 1; }
grep -Fq 'Studies checked 1 theorems' output
touch Studies/Forgotten.lean
reject 'Register Studies.Forgotten'
rm Studies/Forgotten.lean
echo 'axiom unchecked : False' >> Studies.lean
compile Studies
reject 'Unexpected axioms in unchecked'
echo 'theorem unfinished : False := by sorry' > Studies.lean
compile Studies
reject 'sorryAx'
echo 'def emptyExample := 0' > Studies.lean
compile Studies
reject 'No theorems found for Studies'
echo 'theorem application : True := True.intro' > Studies.lean
compile Studies
printf 'import Studies\ntheorem sample : True := True.intro\n' > ResearchLab.lean
compile ResearchLab
reject 'imports study Studies'
echo 'Audit fixtures passed (one valid, five rejected)'
