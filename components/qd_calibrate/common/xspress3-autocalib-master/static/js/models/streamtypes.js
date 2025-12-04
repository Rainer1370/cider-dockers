define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'stream',
		url: '/server/scope/streamtypes',

		opts: function() {
			opts = ''
			_.each(this.get('types'), function(name, key) {
				opts += '<option value="'+key+'">'+name+'</option>'
			})

			return opts
		}
	})



})