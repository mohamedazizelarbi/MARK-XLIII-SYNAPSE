"""Check the actual release index and an English paraphrase without running a browser."""
import unittest
from discover_app import find, server, METHODS, MODES, threadpool_limits


def smoke():
    with threadpool_limits(limits=1), server(public=True) as http:
        engine, labels = http.engine, http.labels
        if len(labels) != 11305 or len(engine.keys) != 19528:
            raise AssertionError('Unexpected public catalogue size')
        for method in (*METHODS, 'terms', *MODES):
            hits = find(engine, labels, 'solar panel cleaning', method)['hits']
            if not hits or not hits[0]['papers'][0]['support']:
                raise AssertionError('Missing publication evidence for ' + method)
            print('PASS', method)
        q = 'detecting fraudulent bank transactions'
        paper = find(engine, labels, q, 'semantic')['hits'][0]['papers'][0]
        if paper['title_terms'] or paper['doi'] != '10.1007/978-3-032-26616-3_12':
            raise AssertionError('Semantic example changed')
        if find(engine, labels, 'making drinking water from the sea', 'keyword')['hits']:
            raise AssertionError('Strict evidence safeguard changed')
        print('PASS: 11,305 profiles, 19,528 titles, ten search options and the E5 paraphrase.')


class PublicRelease(unittest.TestCase):
    def test_release(self):
        smoke()


if __name__ == '__main__':
    unittest.main()
