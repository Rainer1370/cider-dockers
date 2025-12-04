#!/bin/bash

# This script deploys a new build onto the EPICS archiver appliance installation at ${DEPLOY_DIR}
# Call this script with the folder that contains the expanded tar.gz; that is, the folder that contains the various WAR files

export JAVA_HOME=${JAVA_HOME}
export PATH=\${JAVA_HOME}/bin:\${PATH}
export TOMCAT_HOME=${TOMCAT_HOME}
export CATALINA_HOME=${TOMCAT_HOME}
export DEPLOY_DIR=${DEPLOY_DIR}
export WARSRC_DIR=/opt/archiver

if [[ ! -f $WARSRC_DIR/mgmt.war ]]
then
	echo "You need to call deployRelease.sh with the folder containing the mgmt and other war files. The folder $WARSRC_DIR does not seem to have a mgmt.war."
	exit 1
fi

echo "Deploying a new release from ${WARSRC_DIR} onto ${DEPLOY_DIR}"
pushd ${DEPLOY_DIR}/mgmt/webapps && /bin/rm -rf mgmt*; /bin/cp ${WARSRC_DIR}/mgmt.war .; /bin/mkdir mgmt; cd mgmt; $JAVA_HOME/bin/jar xf ../mgmt.war; popd; 
pushd ${DEPLOY_DIR}/engine/webapps && /bin/rm -rf engine*; /bin/cp ${WARSRC_DIR}/engine.war .; /bin/mkdir engine; cd engine; $JAVA_HOME/bin/jar xf ../engine.war; popd; 
pushd ${DEPLOY_DIR}/etl/webapps && /bin/rm -rf etl*; /bin/cp ${WARSRC_DIR}/etl.war .; /bin/mkdir etl; cd etl; $JAVA_HOME/bin/jar xf ../etl.war; popd; 
pushd ${DEPLOY_DIR}/retrieval/webapps && /bin/rm -rf retrieval*; /bin/cp ${WARSRC_DIR}/retrieval.war .; /bin/mkdir retrieval; cd retrieval; $JAVA_HOME/bin/jar xf ../retrieval.war; popd;
echo "Done deploying a new release from ${WARSRC_DIR} onto ${DEPLOY_DIR}"

# Post installation steps for changing look and feel etc.
if [[ -f ${WARSRC_DIR}/site_specific_content/template_changes.html ]]
then
  echo "Modifying static content to cater to site specific information"
  java -cp ${DEPLOY_DIR}/mgmt/webapps/mgmt/WEB-INF/classes org.epics.archiverappliance.mgmt.bpl.SyncStaticContentHeadersFooters ${WARSRC_DIR}/site_specific_content/template_changes.html ${DEPLOY_DIR}/mgmt/webapps/mgmt/ui
fi

if [[ -d ${WARSRC_DIR}/site_specific_content/img ]]
then
  echo "Replacing site specific images"
  cp -R ${WARSRC_DIR}/site_specific_content/img/* ${DEPLOY_DIR}/mgmt/webapps/mgmt/ui/comm/img/
fi
