from bootstrap_core.service import BootstrapService
def test_h3_resolves(settings,h3_workflow):
    a=BootstrapService(settings).analyze(h3_workflow); assert len(a.models)==5; assert not a.unresolved; assert a.payload_bytes>40_000_000_000
