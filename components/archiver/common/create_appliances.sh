#export FQ_HOSTNAME=$HOSTNAME
export FQ_HOSTNAME=$(hostname -i)
# Create an appliances.xml file and set up this appliance's identity.
cat > ${DEPLOY_DIR}/appliances.xml <<EOF
 <appliances>
   <appliance>
     <identity>appliance0</identity>
     <cluster_inetport>${FQ_HOSTNAME}:16670</cluster_inetport>
     <mgmt_url>http://${FQ_HOSTNAME}:17665/mgmt/bpl</mgmt_url>
     <engine_url>http://${FQ_HOSTNAME}:17666/engine/bpl</engine_url>
     <etl_url>http://${FQ_HOSTNAME}:17667/etl/bpl</etl_url>
     <retrieval_url>http://localhost:17668/retrieval/bpl</retrieval_url>
     <data_retrieval_url>http://${FQ_HOSTNAME}:17668/retrieval</data_retrieval_url>
   </appliance>
 </appliances>
EOF
