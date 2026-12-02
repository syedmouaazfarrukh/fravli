"""Output consistency checks do not establish perceptual rating accuracy."""
import copy
from fravli import episode
from test_episode import ratings


def issue(category='story', evidence=('f1',)):
    return {'category':category,'evidence_ids':list(evidence)}


def test_deductions_need_retained_same_category_and_shared_evidence():
    values=ratings()
    result=episode.align_assessments_with_findings(values,[issue()])
    assert result[5]['score']==4
    assert all(v['score'] is None for v in result[:5])
    assert values[5]['score']==4
    assert all(v['score'] is None for v in episode.align_assessments_with_findings(values,[issue(evidence=('other',))]))


def test_no_count_formula_or_automatic_positive_rating():
    values=ratings();values[5]['score']=2
    for count in (1,4,10):
        assert episode.align_assessments_with_findings(values,[issue()]*count)[5]['score']==2
    result=episode.align_assessments_with_findings(values,[])
    assert all(v['status']=='not_assessed' and v['score'] is None for v in result)
    assert 'no retained finding' in result[5]['rationale']


def test_positive_rating_cannot_contradict_retained_finding():
    values=ratings()
    for value in values:value['score']=5
    result=episode.align_assessments_with_findings(values,[issue()])
    assert result[5]['score'] is None and 'conflicts' in result[5]['rationale']
    assert all(v['score']==5 for v in result[:5])
    assert values[5]['score']==5


def test_abstention_not_upgraded_even_with_a_finding():
    values=episode.default_assessments();before=copy.deepcopy(values)
    assert episode.align_assessments_with_findings(values,[issue()])==before
