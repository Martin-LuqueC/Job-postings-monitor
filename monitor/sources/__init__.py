"""One module per job system. Each module has:

  search(company, ctx)        -> list of Job   (reads the company's job list)
  details(job, company, ctx)  -> fills in the description (only some systems need it)
"""

from . import ashby, atlassian, eightfold, greenhouse, jibe, lever, oracle, smartrecruiters, workday

FETCHERS = {
    "greenhouse": greenhouse,
    "lever": lever,
    "ashby": ashby,
    "smartrecruiters": smartrecruiters,
    "workday": workday,
    "eightfold": eightfold,
    "oracle": oracle,
    "jibe": jibe,
    "atlassian": atlassian,
}
