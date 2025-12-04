FROM ubuntu:16.04

# Set EPICS environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PATH=${PATH}:/opt/epics/base/bin/linux-x86_64:/opt/epics/synApps/support/utils:/opt/epics/extensions/bin/linux-x86_64

# Run some updates and install dependencies
RUN apt-get update && apt-get install -y \
    autoconf \
    build-essential \
    cmake \
    git \
    iputils-ping \
    libreadline-dev \
    libtool \
    libusb-dev \
    libx11-dev \
    pkg-config \
    python \
    re2c \
    screen \
    usbutils \
    vim \
    wget

# Install procServ to run the IOC in the background with telnet connection
WORKDIR /opt
RUN wget https://github.com/ralphlange/procServ/releases/download/v2.8.0/procServ-2.8.0.tar.gz && \
    tar xvf procServ-2.8.0.tar.gz
WORKDIR /opt/procServ-2.8.0
RUN sh configure --enable-access-from-anywhere && \
    make && make install && \
    cd ..; rm -rf procServ-2.8.0*

ARG SIGRAY_GID=1000
RUN addgroup --gid $SIGRAY_GID sigray
RUN adduser -u $SIGRAY_GID --disabled-password --gecos "" --force-badname --ingroup sigray sigray

# Set EPICS environment variables
ENV PATH=${PATH}:/opt/epics/base/bin/linux-x86_64:/opt/epics/synApps/support/utils:/opt/epics/extensions/bin/linux-x86_64
ENV EPICS_CA_SERVER_PORT=$EPICS_CA_SERVER_PORT
EXPOSE $EPICS_CA_SERVER_PORT

# Get the xpsress 3 area detector plugin
RUN apt-get update && apt-get install -y \
    python-pip \
    fping \
    python-numpy \
    iputils-ping

RUN apt install python-gevent iputils-ping -y
# RUN pip install gevent==1.4.0
# RUN pip install gevent-websocket==0.10.1
#RUN apt-get install -y firefox

WORKDIR /opt
COPY xspress3-autocalib-master /opt/xspress3-autocalib-master

WORKDIR /opt/xspress3-autocalib-master
#COPY interfaces /etc/network/interfaces