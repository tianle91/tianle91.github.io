"""Capture the coordinated historical comparison and the independent payment scenario."""
from pathlib import Path
from staticsites.snapshots import Snapshotter
ROOT=Path(__file__).resolve().parent.parent
class RatesSnapshotter(Snapshotter):
    def generate(self,browser,url,destination=None):
        captures={}
        for name,size in self.VIEWS.items():
            for prefix,anchor in [('', ''),('borrowing-cost-','#cost-title'),('scenario-','#scenario-title')]:
                captures[prefix+name]=self.capture(browser,url+anchor,name,size)
        self.publish(captures,self.SNAPSHOTS if destination is None else destination)
SNAPSHOT=RatesSnapshotter(ROOT,kind='chart',expected_plots=1)
SNAPSHOT.READY=SNAPSHOT.READY.replace("getElementById('readout')","getElementById('rates-summary')").replace("getElementById('inspect-period')","getElementById('benchmark-period')")
SNAPSHOT.READY=f"() => ({SNAPSHOT.READY})() && document.querySelectorAll('.benchmark-line').length===3 && document.getElementById('scenario-payment').textContent.includes('/month')"
if __name__=='__main__':SNAPSHOT.main()
