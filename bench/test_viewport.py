from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == 'darwin', 'The reference timer uses macOS clock_gettime_nsec_np')
class WindowGuard(unittest.TestCase):
    def test_bad_viewport_must_not_generate_a_timing(self):
        with tempfile.TemporaryDirectory() as d:
            probe=Path(d)/'size'
            header=Path(__file__).with_name('frame_window.h')
            c=header.read_text()+"""
int viewwidth=320,viewheight=168;
int main(int argc, char **argv){
    count_view();
    if(argc==2)viewheight=200;
    if(argc==3)viewwidth=288;
    count_view(); boom_report_window(2);return 0;
}
"""
            subprocess.run(['clang','-x','c','-','-o',probe],input=c,text=True,check=True)
            for i in (0,1,2):
                run=subprocess.run([probe]+['bad']*i,capture_output=True,text=True)
                self.assertEqual(run.returncode, 86 if i else 0)
                self.assertEqual('FRAME_WINDOW' in run.stderr,i==0)
