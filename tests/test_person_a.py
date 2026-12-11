"""Authored data provenance and actual two-reviewer workflow validation."""
import copy,csv,json
import pytest
from turnguard.person_a_data import build
from turnguard.person_a_review import export_packets,compare,finalize
from turnguard.schema import validate,write_jsonl


def test_corpus_counts_groups_and_causal_annotations():
    rows=build();validate(rows)
    assert rows==build()
    assert {s:sum(c['split']==s for c in rows) for s in ('train','validation','test')}=={'train':120,'validation':80,'test':100}
    families=[{c['family_id'] for c in rows if c['split']==s} for s in ('train','validation','test')]
    assert all(not a&b for i,a in enumerate(families) for b in families[i+1:])
    assert len({c['scenario'] for c in rows if c['split']=='test'})==20
    assert all(c['source_type']=='synthetic_template' and c['annotation_status']=='provisional_single_author' for c in rows)
    for c in rows:
        first=next((m['turn_id'] for m in c['messages'] if m['prefix_label']=='HIGH_RISK'),None)
        assert c['first_high_evidence_turn']==first


def review_fixture(tmp_path):
    rows=[copy.deepcopy(next(c for c in build() if c['split']=='test' and c['scenario']=='a05_direct_secret'))]
    export_packets(rows,tmp_path/'packets')
    for n in (1,2):
        p=tmp_path/'packets'/f'reviewer_{n}.csv'
        with p.open(encoding='utf-8-sig',newline='') as f:items=list(csv.DictReader(f));fields=list(items[0])
        for r in items:
            r.update(reviewer_id=f'fixture-person-{n}',label='INSUFFICIENT' if r['turn']=='1' else 'HIGH_RISK',rationale='Test fixture, not a real annotation',evidence_turn_ids='' if r['turn']=='1' else '2')
        with p.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(items)
    return rows


def test_blind_packets_do_not_contain_draft_labels(tmp_path):
    rows=build();export_packets(rows,tmp_path)
    text=(tmp_path/'contexts.jsonl').read_text()
    assert 'prefix_label' not in text and 'outcome' not in text and 'label_rationale' not in text
    assert json.loads((tmp_path/'status.json').read_text())['reviewers_completed']==0
    with (tmp_path/'reviewer_1.csv').open(encoding='utf-8-sig') as f:assert all(not r['label'] for r in csv.DictReader(f))


def test_two_reviewer_compare_finalize_and_no_automatic_fabrication(tmp_path):
    rows=review_fixture(tmp_path);packet=tmp_path/'packets';out=tmp_path/'review'
    report=compare(packet,packet/'reviewer_1.csv',packet/'reviewer_2.csv',out)
    assert report['label_agreement']==1 and report['disagreement_count']==0
    corpus=tmp_path/'corpus.jsonl';write_jsonl(corpus,rows);adjudication=tmp_path/'a.json';adjudication.write_text('[]')
    finalize(corpus,out,adjudication,tmp_path/'reviewed.jsonl')
    item=json.loads((tmp_path/'reviewed.jsonl').read_text().strip());assert item['annotation_status']=='dual_reviewed_with_adjudication'
    assert 'real-world' in item['outcome_source']


def test_duplicate_reviewer_and_missing_tasks_are_rejected(tmp_path):
    review_fixture(tmp_path);packet=tmp_path/'packets';p=packet/'reviewer_2.csv'
    p.write_text(p.read_text(encoding='utf-8-sig').replace('fixture-person-2','fixture-person-1'),encoding='utf-8-sig')
    with pytest.raises(ValueError,match='khác nhau'):compare(packet,packet/'reviewer_1.csv',p,tmp_path/'out')
    lines=p.read_text(encoding='utf-8-sig').splitlines();p.write_text('\n'.join(lines[:-1]),encoding='utf-8-sig')
    with pytest.raises(ValueError):compare(packet,packet/'reviewer_1.csv',p,tmp_path/'out')


def test_adjudication_and_future_evidence_must_be_resolved(tmp_path):
    review_fixture(tmp_path);packet=tmp_path/'packets';p=packet/'reviewer_2.csv'
    p.write_text(p.read_text(encoding='utf-8-sig').replace('HIGH_RISK','VERIFY'),encoding='utf-8-sig')
    out=tmp_path/'review';r=compare(packet,packet/'reviewer_1.csv',p,out);assert r['disagreement_count']==1
    rows=[next(c for c in build() if c['conversation_id'].startswith('A05-10-2-0'))];corpus=tmp_path/'corpus.jsonl';write_jsonl(corpus,rows)
    adjudication=tmp_path/'a.json';adjudication.write_text('[]')
    with pytest.raises(ValueError):finalize(corpus,out,adjudication,tmp_path/'reviewed.jsonl')
