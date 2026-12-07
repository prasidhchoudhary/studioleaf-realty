# Studio LEAF Realty: realty.studioleaf.co.in

The South Goa plots site. Hosted free on GitHub Pages from this repository.

## Change a plot (no code)
1. Open `data/plots.csv` on GitHub and click the pencil (Edit).
2. Change a row, or add a new row for a new plot. Set `show` to `no` to hide a plot without deleting it.
3. Click **Commit changes**. About two minutes later the home page, the plot's own page and its WhatsApp preview image are rebuilt automatically.

Columns most often edited: `name`, `area_m2`, `rate_per_m2`, `beach`, `zone`, `approvals`, `status_tag`, `verdict`, `note`, `being_confirmed`.
`checks` is a list like `Title=chk:Lawyer's search to do | Zone=ok:Settlement` where the status is `ok` (Clear), `lik` (Likely clear), `chk` (To check) or `na`.
Never put survey numbers, owner or broker names, or exact map pins in this file: everything here is public.

## Files
- `data/plots.csv`: the plot sheet (the only file you normally edit)
- `src/`: page templates
- `build.py`: builds `index.html` and `p/<id>/` (do not edit those by hand)
- `chandor-shortlist/`: the client shortlist pages
- `thanks/`: shown after someone sends the enquiry form
