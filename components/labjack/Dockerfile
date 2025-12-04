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
    libnet1-dev \
    libpcap0.8-dev \
    libreadline-dev \
    libtool \
    libxext-dev \
    libusb-dev \
    libusb-1.0-0-dev \
    libx11-dev \
    pkg-config \
    re2c \
    screen \
    tzdata \
    usbutils \
    vim \
    wget && \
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
RUN addgroup --gid $SIGRAY_GID sigray && \
    adduser -u $SIGRAY_GID --disabled-password --gecos "" --force-badname --ingroup sigray sigray

FROM epics AS labjack-base

ARG EPICS_CA_SERVER_PORT
EXPOSE $EPICS_CA_SERVER_PORT
ENV EPICS_CA_SERVER_PORT=$EPICS_CA_SERVER_PORT

# Compile synApps from frozen file
COPY assemble_synApps.sh /opt/epics
RUN /bin/bash assemble_synApps.sh
WORKDIR /opt/epics/synApps/support
RUN make release && make

# Install the required labjack LJM library (have to exit 0 because restarting device rules breaks the build)
COPY labjack_ljm_software_2019_07_16_x86_64 /opt/epics/labjack_ljm_software_2019_07_16_x86_64
RUN /opt/epics/labjack_ljm_software_2019_07_16_x86_64/labjack_ljm_installer.run; exit 0

# Clone IOC and compile
RUN mkdir -p /opt/epics/synApps/iocs/ 
WORKDIR /opt/epics/synApps/iocs/

ARG breakpt
RUN git clone https://github.com/epics-modules/LabJack.git
WORKDIR /opt/epics/synApps/iocs/LabJack

# Modify the paths of epics base and support modules in RELEASE
RUN sed -i 's:SUPPORT=/corvette/home/epics/devel:SUPPORT=/opt/epics/synApps/support:' configure/RELEASE
RUN sed -i 's:asyn-4-43:asyn-R4-37:' configure/RELEASE
RUN sed -i 's:busy-1-7-3:busy-R1-7-2:' configure/RELEASE
RUN sed -i 's:autosave-5-10-2:autosave-R5-10:' configure/RELEASE
RUN sed -i 's:EPICS_BASE=/corvette/usr/local/epics-devel/base-7.0.7:EPICS_BASE=/opt/epics/base:' configure/RELEASE
RUN sed -i 's:LABJACK=$(SUPPORT)/labjack:LABJACK=$(TOP)/LabjackSupport:' configure/RELEASE

RUN make clean && make -j

FROM sigray/labjack:$REMOTE_TAG-base AS labjack-variation

# Finally, go to the IOC startup directory
WORKDIR /opt/epics/synApps/iocs/LabJack/iocBoot/iocLabJack_T7

# Hard-code the IP address into st.cmd
ARG LABJACK_IP
RUN sed -i "s/gse-labjack1.cars.aps.anl.gov/$LABJACK_IP/" st.cmd

# Add a missing LABJACK definition
RUN sed -i '/epicsEnvSet PREFIX/s/$/\nepicsEnvSet LABJACK $(TOP)/' st.cmd

# Copy the autosave request files to the IOC's db folder
RUN cp /opt/epics/synApps/iocs/LabJack/LabJackApp/Db/*.req /opt/epics/synApps/iocs/LabJack/db

# Append the post-startup service file to run after IOC INIT
COPY post.cfg* .
RUN echo "< post.cfg" >> st.cmd

# Prevent host file permission issues by making the IOC folder be owned by user sigray and logging in as user sigray
RUN chown -R sigray:sigray /opt/epics/synApps/iocs
USER sigray