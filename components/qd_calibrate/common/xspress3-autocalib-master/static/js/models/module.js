define(['backbone'], function(Backbone) {


	var QPModel = Backbone.Model.extend({

	    details: [
	    	// Used for Event Timing
            { regexp: /trig_b_ave_phase3_\d+/, rows: 10, labels:
                [{ name: 'Signal' }, { name: 'OTD', yaxis: 2 }, { name: 'CFD', yaxis: 2 }, { name: 'Over Threshold Trigger C', yaxis: 2 },
                { name: 'Fit to Leakage Ramp' }, { name: 'Signal - Leakage Ramp' }, { name: '1st Diff' }, { name: '2nd Diff' }, 
                { name: '1st Diff (ringing removed)' }, { name: '2nd Diff (ringing removed)' }]
            },

            // Used for Event Shape
            { regexp: /ev_shape_ave_phase3_\d+/, rows: 6, labels: 
            	[{ name: 'Signal' }, { name: 'OTD', yaxis: 2 }, { name: 'CFD', yaxis: 2 }, { name: 'Over Threshold Trigger C', yaxis: 2 }, 
            	 { name: 'Fit to Leakage Ramp' }, { name: 'Signal - Leakage Ramp' }]
            }
        ],


		initialize: function(attrs,options) {
			this.queryParams = {}
		},

		doFetch: function(options) {
			var det = null
			_.each(this.details, function(d,i) {
				if (d.regexp.test(this.queryParams.module)) det = d
			}, this)
			this.set('details', det)

			if (!options) options = {}
			if (!('data' in options)) options.data = {}

			var params = {}
			if (this.queryParams) {
				_.each(this.queryParams, function(v, k) {
					params[k] = _.isFunction(v) ? v() : v
				}, this)

				if (det && det.rows) params['end_y'] = det.rows
			}
			options.data = _.extend({}, options.data, params)

			// return Backbone.Model.prototype.fetch.apply(this, moo)
			return this.fetch(options)
		},

		// queryParams: {}
	})


	// return Backbone.Model.extend(_.extend({}, QueryParamModel, {
	return QPModel.extend({
		idAttribute: 'module',
		url: '/module/data',
	})



})