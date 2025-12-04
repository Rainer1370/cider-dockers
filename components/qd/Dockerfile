ARG REMOTE_TAG
FROM ubuntu:18.04 AS epics

# Set EPICS environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PATH=${PATH}:/opt/epics/base/bin/linux-x86_64:/opt/epics/synApps/support/utils:/opt/epics/extensions/bin/linux-x86_64

# Run some updates, install EPICS dependencies, make an epics directory
RUN apt-get update && apt-get install -y \
    autoconf \
    build-essential \
    cmake \
    git \
    iputils-ping \
    libreadline-dev \
    libtool \
    libxext-dev \ 
    libusb-dev \
    libx11-dev \
    pkg-config \
    python3 \
    re2c \
    screen \
    tzdata \
    usbutils \
    vim \
    wget \
    udev && \
    mkdir -p /opt/epics

# Install procServ to run the IOC in the background with telnet connection
WORKDIR /opt
RUN wget https://github.com/ralphlange/procServ/releases/download/v2.8.0/procServ-2.8.0.tar.gz && \
    tar xvf procServ-2.8.0.tar.gz
WORKDIR /opt/procServ-2.8.0
RUN sh configure --enable-access-from-anywhere && \
    make && make install && \
    cd ..; rm -rf procServ-2.8.0*

# Compile EPICS base
WORKDIR /opt/epics
RUN wget https://epics.anl.gov/download/base/base-3.15.6.tar.gz && \
    tar xvzf base-3.15.6.tar.gz && \
    ln -sf base-3.15.6 base
WORKDIR /opt/epics/base
RUN make clean && make -j
WORKDIR /opt/epics

ARG SIGRAY_GID=1000
RUN addgroup --gid $SIGRAY_GID sigray
RUN adduser -u $SIGRAY_GID --disabled-password --gecos "" --force-badname --ingroup sigray sigray


FROM epics AS qd-base

ARG EPICS_CA_SERVER_PORT
EXPOSE $EPICS_CA_SERVER_PORT
ENV EPICS_CA_SERVER_PORT=$EPICS_CA_SERVER_PORT

# Compile synApps from frozen file
COPY assemble_synapps.sh /opt/epics
RUN ./assemble_synapps.sh
WORKDIR /opt/epics/synApps/support
RUN make clean && make -j

RUN apt-get update && apt-get install -y rsync

# Clone xspress3 area detector plugin
WORKDIR /opt/epics/synApps/support/areaDetector-R3-7
ARG BITBUCKET_APP_PASSWORD
RUN git clone https://sigraydeployment:$BITBUCKET_APP_PASSWORD@bitbucket.org/sigray/xspress3.git
WORKDIR xspress3
RUN make clean && make

# Create the IOC executable
WORKDIR iocs/xspress3IOC
RUN make

# # FROM sigray/qd:$REMOTE_TAG-base AS qd-variation

# Finally, go back to IOC directory
WORKDIR /opt/epics/synApps/support/areaDetector-R3-7/xspress3/iocs/xspress3IOC/iocBoot/iocDualMini_4Channel

# Make sure IOC has the correct file ownership so it can reference its files
RUN chown -R sigray:sigray /opt/epics/synApps/support/areaDetector-R3-7/xspress3

USER sigray
