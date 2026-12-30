# Incident report: borrower checks failing after a release

This was a practice incident. I released the problem on purpose, using made-up data and simulated traffic.

## Summary

On December 29, 2026, a release caused about 30% of borrower checks to fail with a 500 error. The SLO alert caught it, and I rolled it back through Git. The rollback was committed 6 minutes and 21 seconds after the bad release.

![Requests per second by status code](incident.png)

## Timeline (Eastern Time)

| Time | Event |
|---|---|
| 7:09:09 PM | Bad release committed |
| 7:10:53 PM | Error rate crossed the alert limit of 7.2% |
| About 7:11:53 PM | Alert fired after one minute over the limit |
| 7:15:30 PM | Release undone with `git revert` |
| 7:20:21 PM | Alert cleared |

## What went wrong

The release set `failPercent` to 30, so about 3 in 10 borrower checks failed.

Argo CD still showed the app as Healthy, and every pod was Running. The health check only asks whether the app is up. It does not check whether borrower checks work.

## What went well

- The alert measured what users see, so it caught a problem the health checks missed.
- The rollback was one Git commit, with no manual change to the cluster.
- The history shows exactly what changed and when.

## A second problem

The graph shows a gap of about two and a half minutes after the rollback. Prometheus could still read all three pods, so monitoring was working.

I restarted the pods while sending constant requests, and more than 20 requests failed. Old pods were closing before traffic had moved away from them. The gap was most likely the traffic generator waiting on one of those closed connections, because it had no time limit.

I added a 5 second `preStop` delay, so a pod keeps answering while traffic moves away.

| Same 60 second test | Failed requests |
|---|---|
| Before the fix | More than 20 |
| After the fix | 0 of 6,916 |

## What I would do next

- Send new releases to a small share of traffic first, and stop if errors rise.
- Send alerts to a chat or paging tool. Today they only show in Prometheus.
- Add time limits and retries to anything that calls this service.