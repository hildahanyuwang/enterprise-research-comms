"""The end-to-end research communications workflow.

The rest of the toolkit is a set of instruments: one command charts a slice, one
checks prose against the data, one lays out a brief. Using them well means knowing
nine commands and the order to call them in. This package is the order.

    inspect   read a folder of research material and report what is in it
    propose   compute candidate findings from one table, with their evidence
    template  write a PRODUCTION_BRIEF.md to fill in
    produce   execute a production brief and make the products
    assemble  collect the products into a publication folder with an index

Nothing here decides what the story is. `propose` computes every comparison the data
supports and says which are arithmetically true; choosing which one matters, and
writing the sentence that carries it, is editorial work. The division is deliberate:
arithmetic, rendering and export stay in code, where they are testable and repeatable;
judgement stays with whoever is accountable for the piece.
"""

from __future__ import annotations

SCHEMA = "erct-comms/1"
