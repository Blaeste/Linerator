# Third-party notices

Linerator is under the MIT license, in [LICENSE](LICENSE), except for what this
file lists: the parts from francinette keep its MIT license, given below, and
the libraries in `vendor/` keep their own licenses.

## francinette

Some tests come from the get_next_line tests of fsoares in
[francinette](https://github.com/xicodomingues/francinette), in
[tests/get_next_line/fsoares/](https://github.com/xicodomingues/francinette/tree/master/tests/get_next_line/fsoares):

- the file of the read error, `READ_ERROR` in [liner/files.py](liner/files.py),
  is their
  [read_error.txt](https://github.com/xicodomingues/francinette/blob/master/tests/get_next_line/fsoares/read_error.txt)
  as it is;
- the test of a `read()` that fails, then the file opened again
  (`read_reopen` in [engine/harness.c](engine/harness.c), the cases
  `read_errors/error_then_reopen_buffer_<size>`), follows their test of
  `read_error.txt` in
  [tester.c](https://github.com/xicodomingues/francinette/blob/master/tests/get_next_line/fsoares/tester.c):
  two lines read, then every `read()` fails until `get_next_line` returns
  NULL, then the file is opened again and read from its start;
- the files of the lines around `BUFFER_SIZE` (`limit_contents()` in
  [liner/suite.py](liner/suite.py), the cases `limits_10/…` and
  `limits_42/…`) take the 18 shapes of their `limits` test in `tester.c`,
  made for any `BUFFER_SIZE`: at 10, they are the same lines, with digits
  instead of letters.

The other tests of Linerator are its own. The ideas taken from
[gnlTester](https://github.com/Tripouille/gnlTester) are said in the README:
no code or file of it is copied. francinette is under the MIT license:

```text
MIT License

Copyright (c) 2021 Francisco

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## The libraries in vendor/

textual, rich, platformdirs and typing_extensions are copied in `vendor/`,
each under its own license, in [vendor/LICENSES/](vendor/LICENSES/). See
[vendor/README.md](vendor/README.md).
