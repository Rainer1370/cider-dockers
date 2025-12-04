define(['marionette',
	'collections/gologs',
	'views/table'
	], function(Marionette, GOLogs, TableView) {

	return Marionette.LayoutView.extend({
		template: _.template('<select name="log" class="ra"></select><div class="summary"></div>'),

		regions: {
			sum: '.summary',
		},

		ui: {
			log: 'select[name=log]'
		},

		events: {
			'change @ui.log': 'loadLog',
		},

		initialize: function() {
			this.logs = new GOLogs()
			this.ready = this.logs.fetch()
			this.summary = new Backbone.Collection()
		},


		updateLogs:function() {
			this.ui.log.html(this.logs.opts())
			var l = this.logs.last()
			this.ui.log.val(l.get('date'))

			this.loadLog()
		},

		loadLog: function(e) {
			var log = this.logs.findWhere({ date: this.ui.log.val() })
			if (log) {
				this.summary.reset(log.get('channels'))
			}
		},

		onRender: function() {
			this.sum.show(new TableView({
                pages: false,
                collection: this.summary,
                columns: [
                    { name: 'channel', label: 'Channel', cell: 'string', editable: false },
                    { name: 'gain', label: 'Gain (x)', cell: 'number', editable: false },
                    { name: 'offset', label: 'Offset', cell: 'integer', editable: false },
                    { name: 'range', label: 'Range', cell: 'integer', editable: false },
                    { name: 'rpc', label: 'Range (%)', cell: 'number', decimals: 1, editable: false },
                    { name: 'centre', label: 'Centre', cell: 'integer', editable: false },
                    { name: 'ce', label: 'Centring Error (%)', cell: 'number', decimals: 1 ,editable: false },
                    { name: 'vlow', label: 'VLow', cell: 'number', decimals: 1 ,editable: false },
                    { name: 'vhigh', label: 'VHigh', cell: 'number', decimals: 1 ,editable: false },
                ],
                backgrid: {
                  	emptyText: 'No summary loaded'
                }
            }))

            $.when(this.ready).done(this.updateLogs.bind(this))
		},

	})

})