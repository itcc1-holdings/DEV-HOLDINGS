RUN apt-get update -y && \
apt-get install wget -y && \
cd /tmp/ && \
wget https://mirror.freedif.org/TDF/libreoffice/stable/24.2.5/deb/x86_64/LibreOffice_24.2.5_Linux_x86-64_deb.tar.gz && \
tar xvf LibreOffice_24.2.5_Linux_x86-64_deb.tar.gz && \
cd ./LibreOffice_24.2.5.2_Linux_x86-64_deb/DEBS/ && \
dpkg -i *.deb && \
apt-get install libxinerama1 -y && \
apt-get install libdbus-1-3 -y && \
apt-get install libglib2.0-0 -y && \
apt-get install libcups2 -y && \
apt-get install libsm6 -y && \
echo "deb http://ftp.debian.org/debian stretch main" | tee -a /etc/apt/sources.list  && \
apt-get update -y && \
apt-get install libreoffice-java-common default-jre -y && \
ln -s /usr/local/bin/libreoffice24.2 /usr/local/bin/libreoffice