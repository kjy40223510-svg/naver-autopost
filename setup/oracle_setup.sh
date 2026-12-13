#!/bin/bash
# 오라클 클라우드(한국 리전, Ubuntu) 서버 1회 설치: 네이버 발행용 GitHub 셀프 호스티드 러너
# 사용: bash oracle_setup.sh <GitHub 러너 등록 토큰>
# - 원격 데스크톱(xrdp)은 SSH 터널로만 접속 (외부 포트 안 엶)
# - 네이버 로그인은 이 서버 화면에서 사용자가 직접 1회 → ~/naver_profile 에만 저장
set -e
TOKEN="$1"; [ -z "$TOKEN" ] && { echo "사용: bash oracle_setup.sh <러너 토큰>"; exit 1; }
REPO=https://github.com/kjy40223510-svg/naver-autopost
sudo timedatectl set-timezone Asia/Seoul
sudo apt-get update -q
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q git curl jq xvfb python3-venv python3-pip \
  fonts-nanum fonts-noto-color-emoji xfce4 xfce4-terminal xrdp dbus-x11
# 원격 데스크톱: xfce 세션, localhost에서만 받기 (SSH 터널 전용)
echo xfce4-session > ~/.xsession
sudo sed -i 's/^port=3389/port=tcp:\/\/127.0.0.1:3389/' /etc/xrdp/xrdp.ini || true
sudo adduser xrdp ssl-cert >/dev/null 2>&1 || true
sudo systemctl enable --now xrdp && sudo systemctl restart xrdp
# Node + Claude Code CLI
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - >/dev/null
sudo apt-get install -y -q nodejs
sudo npm install -g @anthropic-ai/claude-code
# Python + Playwright
python3 -m venv ~/venv
~/venv/bin/pip install -q playwright pillow
sudo ~/venv/bin/python -m playwright install-deps chromium
~/venv/bin/python -m playwright install chromium
mkdir -p ~/naver_profile
# 로그인용 바탕화면 바로가기 스크립트
git clone -q $REPO ~/naver_autopost_login || (cd ~/naver_autopost_login && git pull -q)
cat > ~/네이버로그인.sh <<'EOS'
#!/bin/bash
cd ~/naver_autopost_login && git pull -q
NAVER_PROFILE=$HOME/naver_profile ~/venv/bin/python login.py
read -p "엔터를 누르면 닫힙니다"
EOS
chmod +x ~/네이버로그인.sh
# GitHub 러너
ARCH=$(uname -m); [ "$ARCH" = aarch64 ] && A=arm64 || A=x64
mkdir -p ~/actions-runner && cd ~/actions-runner
V=$(curl -s https://api.github.com/repos/actions/runner/releases/latest | jq -r .tag_name | sed 's/^v//')
curl -fsSL -o r.tgz https://github.com/actions/runner/releases/download/v$V/actions-runner-linux-$A-$V.tar.gz
tar xzf r.tgz && rm r.tgz
./config.sh --unattended --replace --url $REPO --token "$TOKEN" --labels naver-kr --name oracle-kr
sudo ./svc.sh install "$USER" && sudo ./svc.sh start
echo; echo "SETUP_DONE — 다음: 이 서버 비밀번호 설정 (sudo passwd $USER) 후 원격 데스크톱으로 접속해 ~/네이버로그인.sh 실행"
