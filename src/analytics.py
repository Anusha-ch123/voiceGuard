from contextlib import closing


def summary(store):
    with closing(store.connect()) as db:
        db.execute("BEGIN")
        totals=db.execute("""SELECT count(*),coalesce(sum(replays),0),avg(duration_ms),
                            coalesce(sum(json_extract(report,'$.review')),0),count(distinct call_key) FROM audits""").fetchone()
        base=" FROM audits a,json_each(a.report,'$.findings') AS f WHERE json_extract(f.value,'$.status')='violation' "
        def groups(expr,source):
            return dict(db.execute("SELECT "+expr+",count(*)"+source+"GROUP BY 1 ORDER BY 2 DESC LIMIT 100"))
        result=dict(audits=totals[0],duplicates=totals[1],mean_ms=totals[2],review_required=totals[3],calls=totals[4],
                    outcomes=groups("outcome"," FROM audits "),states=groups("state"," FROM reviews "),
                    severity=groups("json_extract(f.value,'$.severity')",base),
                    policies=groups("json_extract(f.value,'$.policy')",base),
                    agents=groups("coalesce(a.agent,'Unspecified')",base),
                    daily=[dict(day=d,calls=n,ms=ms) for d,n,ms in db.execute("SELECT date(created),count(*),avg(duration_ms) FROM audits WHERE created IS NOT NULL GROUP BY 1 ORDER BY 1 DESC LIMIT 30")],
                    violation_days=groups("date(a.created)",base+"AND a.created IS NOT NULL "))
        return result
