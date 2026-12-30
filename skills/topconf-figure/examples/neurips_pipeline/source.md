# How topconf-figure works

This page stands in for the paper: contract.json quotes it, and `f.save()` checks the drawing against both.

The library is built once. The accepted papers of ICML, NeurIPS and ICRA in 2025 and 2026 number 29,427. A stratified sample of 1,079 papers is drawn from them: at random and by topic, the top-scored, the well-presented, and the award-winning and most cited ones. The sample is used twice. To measure, 3,244 figures are taken apart for text size, line width and fonts. To read, 2,043 figures are looked at for their types, their looks and what works in them. Both results go into the rules and parts library, which holds figure types, part code, the check script, sizes and a palette.

Everything else runs for every figure. A contract lists the parts and the arrows of the figure, each with a quote from the paper. The figure artist, a sub-agent, receives the contract, compares a few drafts and draws one of them at final print size with the part code. Checks then look at geometry, at form and at the contract; their limits come from the check script. What fails a check goes back to the artist to fix. The figure critic, a second sub-agent, reads the picture before the paper and never sees the drafts. What it misreads goes back to the artist to revise. What is handed over is the PDF and caption of the best round, which need not be the last round.
