FROM rockylinux:8

RUN dnf update -y && dnf install -y \
git \
vim \
wget \
python3 \
curl \
findutils \
sudo

# Install docker compose
RUN dnf install -y 'dnf-command(config-manager)'
RUN dnf config-manager --add-repo=https://download.docker.com/linux/centos/docker-ce.repo
RUN dnf install -y docker-ce docker-ce-cli docker-compose-plugin

# Install GNU parallel
RUN dnf install -y bzip2 make
RUN wget http://ftp.gnu.org/gnu/parallel/parallel-latest.tar.bz2
RUN tar -xvf parallel-latest.tar.bz2
RUN cd parallel-2* && \
    ./configure && \
    make && \
    make install
