import marimo

__generated_with = "0.23.13"
app = marimo.App()


@app.cell
def _():
    from dataclasses import dataclass
    from pathlib import Path
    import re
    import json

    import xapian

    return Path, json, xapian


@app.cell
def _():
    from search.org import index_org_file, TYPES, ORG_RE

    return ORG_RE, TYPES, index_org_file


@app.cell
def _(index_org_file):
    def index_file(database, path):
        if path.suffix == ".org":
            index_org_file(database, path)

    return


@app.cell
def _(Path):
    notes_path = Path.home() / "Projets" / "org"
    return (notes_path,)


@app.cell
def _(TYPES, notes_path):
    dirs = [notes_path / t for t in TYPES]
    return (dirs,)


@app.cell
def _(ORG_RE, dirs):
    orgs = [p for d in dirs for p in d.iterdir() if ORG_RE.match(p.name)]
    return (orgs,)


@app.cell
def _(index_org_file, orgs, xapian):
    def index():
        database = xapian.WritableDatabase("db/", xapian.DB_CREATE_OR_OPEN)
        try:
            for p in orgs:
                index_org_file(database, p)
        finally:
            database.close()

    index()
    return


@app.cell
def _(json, xapian):
    def search_in_db(dbpath, querystring, offset=0, pagesize=20):
        # offset - defines starting point within result set
        # pagesize - defines number of records to retrieve

        # Open the database we're going to search.
        db = xapian.Database(dbpath)

        # Set up a QueryParser with a stemmer and suitable prefixes
        queryparser = xapian.QueryParser()
        queryparser.set_stemmer(xapian.Stem("fr"))
        queryparser.set_stemming_strategy(queryparser.STEM_SOME)
        # Start of prefix configuration.
        queryparser.add_prefix("titre", "S")
        queryparser.add_prefix("cat", "XT")
        # End of prefix configuration.

        # And parse the query
        query = queryparser.parse_query(querystring)

        # Use an Enquire object on the database to run the query
        enquire = xapian.Enquire(db)
        enquire.set_query(query)

        # And print out something about each match
        matches = []
        for match in enquire.get_mset(offset, pagesize):
            fields = json.loads(match.document.get_data().decode('utf8'))
            print("%(rank)d: #%(docid)03d %(title)s" % {
                'rank': match.rank + 1,
                'docid': match.docid,
                'title': fields.get('title', ''),
                })
            matches.append(match.docid)

        return matches

    return (search_in_db,)


@app.cell
def _(search_in_db):
    search_in_db("db/", "élus")
    return


if __name__ == "__main__":
    app.run()
